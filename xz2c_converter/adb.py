"""Cross-platform ADB wrapper supporting TWRP and Lineage Recovery."""

from __future__ import annotations

import os
import shlex
import shutil
import subprocess
import time
from dataclasses import dataclass

from .i18n import Translator

BY_NAME_CANDIDATES = (
    "/dev/block/bootdevice/by-name",
    "/dev/block/platform/soc/1d84000.ufshc/by-name",
    "/dev/block/by-name",
)


class AdbError(RuntimeError):
    """Raised when an ADB or recovery device operation fails."""


@dataclass(frozen=True)
class DeviceInfo:
    serial: str
    state: str
    model: str
    device: str
    product: str
    by_name_dir: str
    active_slot: str = ""


def find_adb(tr: Translator | None = None) -> str:
    """Locate adb executable from XZ2C_ADB, PATH, or local platform-tools."""
    tr = tr or Translator("en")
    env_adb = os.environ.get("XZ2C_ADB")
    if env_adb and os.path.isfile(env_adb):
        return env_adb

    which_adb = shutil.which("adb")
    if which_adb:
        return which_adb

    exe_name = "adb.exe" if os.name == "nt" else "adb"
    here = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    for candidate in (
        os.path.join(here, "platform-tools", exe_name),
        os.path.join(os.getcwd(), "platform-tools", exe_name),
    ):
        if os.path.isfile(candidate):
            return candidate

    raise AdbError(tr.t("adb_not_found"))


class AdbClient:
    """Thin subprocess wrapper around adb for recovery operations."""

    def __init__(self, serial: str | None = None, tr: Translator | None = None) -> None:
        self.tr = tr or Translator("en")
        self.adb_path = find_adb(self.tr)
        self.serial = serial
        self._by_name_dir: str | None = None

    def _base_cmd(self) -> list[str]:
        cmd = [self.adb_path]
        if self.serial:
            cmd.extend(["-s", self.serial])
        return cmd

    def run(self, args: list[str], check: bool = True, text: bool = True) -> subprocess.CompletedProcess:
        proc = subprocess.run(
            self._base_cmd() + args,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=text,
            encoding="utf-8" if text else None,
            errors="replace" if text else None,
        )
        if check and proc.returncode != 0:
            err = (proc.stderr or proc.stdout or "").strip()
            if isinstance(err, bytes):
                err = err.decode("utf-8", "replace")
            raise AdbError(f"adb {' '.join(args)} failed ({proc.returncode}): {err}")
        return proc

    def list_devices(self) -> list[tuple[str, str]]:
        proc = subprocess.run(
            [self.adb_path, "devices"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if proc.returncode != 0:
            raise AdbError(proc.stderr.strip() or "adb devices failed")
        devices: list[tuple[str, str]] = []
        for line in proc.stdout.splitlines()[1:]:
            parts = line.strip().split()
            if len(parts) >= 2:
                devices.append((parts[0], parts[1]))
        return devices

    def ensure_recovery_root(self) -> DeviceInfo:
        """Verify a single device is in recovery mode and running as root."""
        devs = self.list_devices()
        rec_devs = [(s, st) for s, st in devs if st == "recovery"]
        if not rec_devs:
            raise AdbError(self.tr.t("adb_no_device"))
        if self.serial is None:
            if len(rec_devs) > 1:
                raise AdbError(self.tr.t("adb_multiple_devices"))
            self.serial = rec_devs[0][0]
        else:
            if not any(s == self.serial for s, _ in rec_devs):
                raise AdbError(self.tr.t("adb_no_device"))

        uid = self.shell("id -u").strip()
        if uid != "0":
            self.run(["root"], check=False)
            uid = self.shell("id -u").strip()
            if uid != "0":
                raise AdbError(self.tr.t("adb_not_root", uid=uid))

        by_name = self.resolve_by_name_dir()
        model = self.getprop("ro.product.model")
        device = self.getprop("ro.product.device")
        product = self.getprop("ro.build.product")
        active_slot = self.detect_active_slot()
        return DeviceInfo(
            serial=self.serial,
            state="recovery",
            model=model,
            device=device,
            product=product,
            by_name_dir=by_name,
            active_slot=active_slot,
        )

    def detect_active_slot(self) -> str:
        """Return 'a' or 'b' for the currently active A/B slot, or '' if unknown."""
        suffix = self.getprop("ro.boot.slot_suffix").lstrip("_").lower()
        if suffix in ("a", "b"):
            return suffix
        cur = self.shell("bootctl get-current-slot 2>/dev/null", check=False).strip()
        if cur == "0":
            return "a"
        if cur == "1":
            return "b"
        return ""

    def shell(self, command: str, check: bool = True) -> str:
        proc = self.run(["shell", command], check=check, text=True)
        return proc.stdout

    def getprop(self, name: str) -> str:
        return self.shell(f"getprop {shlex.quote(name)}", check=False).strip()

    def push(self, local_path: str, remote_path: str) -> None:
        self.run(["push", local_path, remote_path], check=True, text=True)

    def pull(self, remote_path: str, local_path: str) -> None:
        self.run(["pull", remote_path, local_path], check=True, text=True)

    def resolve_by_name_dir(self) -> str:
        if self._by_name_dir:
            return self._by_name_dir
        for candidate in BY_NAME_CANDIDATES:
            out = self.shell(f"[ -d {shlex.quote(candidate)} ] && echo OK", check=False).strip()
            if out == "OK":
                self._by_name_dir = candidate
                return candidate
        raise AdbError(self.tr.t("adb_byname_missing"))

    def part_path(self, name: str) -> str:
        return f"{self.resolve_by_name_dir()}/{name}"

    def partition_exists(self, name: str) -> bool:
        path = self.part_path(name)
        return self.shell(f"[ -b {shlex.quote(path)} ] && echo OK", check=False).strip() == "OK"

    def wait_for_partition(self, name: str, timeout_s: float = 6.0, poll_s: float = 0.3) -> bool:
        """Poll until by-name block device symlink exists or timeout expires."""
        deadline = time.monotonic() + timeout_s
        while True:
            if self.partition_exists(name):
                return True
            if time.monotonic() >= deadline:
                return False
            time.sleep(poll_s)

    def get_block_size(self, dev_path: str) -> int:
        out = self.shell(f"blockdev --getsize64 {shlex.quote(dev_path)}").strip()
        return int(out)

    def read_binary_dd(self, cmd: str, local_path: str, expected_bytes: int | None = None) -> int:
        """Stream binary output from adb exec-out to local_path without text mangling."""
        proc = subprocess.run(
            self._base_cmd() + ["exec-out", cmd],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=False,
        )
        if proc.returncode != 0:
            err = proc.stderr.decode("utf-8", "replace").strip()
            raise AdbError(f"exec-out failed ({proc.returncode}): {err}")
        os.makedirs(os.path.dirname(os.path.abspath(local_path)), exist_ok=True)
        with open(local_path, "wb") as f:
            f.write(proc.stdout)
        size = len(proc.stdout)
        if expected_bytes is not None and size != expected_bytes:
            raise AdbError(f"Read {size} B into {local_path}, expected {expected_bytes} B")
        return size

    def read_partition_to_file(self, dev_path: str, local_path: str, bs: int = 1048576) -> int:
        expected = self.get_block_size(dev_path)
        return self.read_binary_dd(
            f"dd if={shlex.quote(dev_path)} bs={bs} 2>/dev/null",
            local_path,
            expected_bytes=expected,
        )

    def remote_md5(self, dev_path: str) -> str:
        out = self.shell(
            f"dd if={shlex.quote(dev_path)} bs=4096 2>/dev/null | md5sum"
        ).strip()
        return out.split()[0].lower()

    def unmount_sda_partitions(self) -> None:
        """Unmount any mounted /dev/block/sda* or /system /vendor /data /oem paths."""
        script = (
            "for p in $(awk '$1 ~ /sda|by-name|dm-/ {print $2}' /proc/mounts); do "
            'umount "$p" 2>/dev/null || umount -l "$p" 2>/dev/null || true; '
            "done; "
            "for m in /system /system_root /vendor /data /oem /sdcard; do "
            'umount "$m" 2>/dev/null || true; '
            "done"
        )
        self.shell(script, check=False)

    def reread_partition_table(self) -> tuple[bool, str]:
        self.shell("sync", check=False)
        proc = self.run(["shell", "blockdev --rereadpt /dev/block/sda"], check=False, text=True)
        out = (proc.stdout + "\n" + proc.stderr).strip()
        if proc.returncode == 0:
            self.shell(
                'for u in /sys/block/sda/sda*/uevent; do [ -w "$u" ] && echo add > "$u" 2>/dev/null || true; done',
                check=False,
            )
            self.wait_for_partition("userdata", timeout_s=6.0)
        return proc.returncode == 0, out
