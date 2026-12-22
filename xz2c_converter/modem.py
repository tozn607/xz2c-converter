"""Modem, EFS, pstore diagnostics, and OEM IMS/VoLTE repair.

EFS rebuild unlock, pstore panic triage, and OEM cust.prop/modem.conf
fixes are adapted from XZ2C-tutorial-tools_v1.0 by zywro
(https://github.com/Ray9426).
"""

from __future__ import annotations

import os
import shlex
import tempfile
from dataclasses import dataclass

from .adb import AdbClient, DeviceInfo
from .backup import (
    EFS_ALL_ZERO_2MIB_MD5,
    EFS_PARTITIONS,
    compute_file_hashes,
    file_is_all_zero,
    run_full_backup,
)
from .gpt import SECTOR_SIZE
from .i18n import Translator

IMS_CUST_PROPS: tuple[tuple[str, str], ...] = (
    ("persist.dbg.volte_avail_ovr", "1"),
    ("persist.dbg.vt_avail_ovr", "1"),
    ("persist.dbg.ims_volte_enable", "1"),
    ("persist.dbg.wfc_avail_ovr", "0"),
)

PANIC_PATTERNS: tuple[str, ...] = (
    "subsys-restart",
    "modem crashed",
    "Fatal error on the modem",
    "smem_get_entry_no_rlock failed",
    "dm-verity",
    "avb",
    "Verified boot",
    "Kernel panic",
)


class ModemError(RuntimeError):
    """Raised when modem or EFS repair validation fails."""


@dataclass
class ModemDiagnosis:
    efs_status: dict[str, dict]
    efs_all_zero: list[str]
    pstore_present: bool
    panic_indicators: list[str]
    modem_conf: str | None
    cust_prop_has_ims: bool


def parse_pstore_panics(log_text: str) -> list[str]:
    """Return matched panic indicator strings from console-ramoops text."""
    found: list[str] = []
    lower = log_text.lower()
    for pat in PANIC_PATTERNS:
        if pat.lower() in lower:
            found.append(pat)
    return found


def merge_cust_prop(existing_text: str, props: tuple[tuple[str, str], ...] = IMS_CUST_PROPS) -> tuple[str, int]:
    """Idempotently append missing IMS properties to cust.prop content."""
    lines = existing_text.splitlines()
    existing_keys = set()
    for line in lines:
        stripped = line.strip()
        if stripped and not stripped.startswith("#") and "=" in stripped:
            existing_keys.add(stripped.split("=", 1)[0].strip())

    added = 0
    for key, val in props:
        if key not in existing_keys:
            lines.append(f"{key}={val}")
            existing_keys.add(key)
            added += 1

    out = "\n".join(lines)
    if out and not out.endswith("\n"):
        out += "\n"
    return out, added


def diagnose_modem(adb: AdbClient, slot: str = "a", tr: Translator | None = None, printer=print) -> ModemDiagnosis:
    """Inspect EFS partitions, pstore panic log, and OEM config (read-only)."""
    tr = tr or Translator("en")
    efs_status: dict[str, dict] = {}
    efs_all_zero: list[str] = []

    printer(tr.t("modem_diag_efs"))
    for name in ("modemst1", "modemst2", "fsg", "fsc"):
        if not adb.partition_exists(name):
            continue
        dev = adb.part_path(name)
        sz = adb.get_block_size(dev)
        md5 = adb.remote_md5(dev)
        is_zero = md5 == EFS_ALL_ZERO_2MIB_MD5
        if name in EFS_PARTITIONS and is_zero:
            efs_all_zero.append(name)
        efs_status[name] = {"size": sz, "md5": md5, "all_zero": is_zero}
        printer(f"  {name:<10} size={sz} B  md5={md5}" + (" [ALL-ZERO!]" if is_zero else ""))

    if len(efs_status) >= 3:
        core_md5s = [efs_status[n]["md5"] for n in EFS_PARTITIONS if n in efs_status]
        if len(core_md5s) == 3 and len(set(core_md5s)) == 1:
            for n in EFS_PARTITIONS:
                if n not in efs_all_zero:
                    efs_all_zero.append(n)

    printer(tr.t("modem_diag_pstore"))
    pstore_text = adb.shell("cat /sys/fs/pstore/console-ramoops-0 2>/dev/null", check=False)
    pstore_present = bool(pstore_text.strip())
    panic_indicators: list[str] = []
    if not pstore_present:
        printer(tr.t("modem_pstore_none"))
    else:
        panic_indicators = parse_pstore_panics(pstore_text)
        if panic_indicators:
            printer(tr.t("modem_pstore_panic", indicators=", ".join(panic_indicators)))
        else:
            printer(tr.t("modem_pstore_clean"))

    modem_conf: str | None = None
    cust_has_ims = False
    oem_part = f"oem_{slot}"
    if adb.partition_exists(oem_part):
        oem_dev = adb.part_path(oem_part)
        mp = "/tmp/xz2c_oem_diag"
        adb.shell(f"umount {shlex.quote(oem_dev)} 2>/dev/null || true", check=False)
        adb.shell(f"mkdir -p {mp} && mount -t ext4 -o ro {shlex.quote(oem_dev)} {mp}", check=False)
        try:
            conf_raw = adb.shell(f"cat {mp}/modem-config/modem.conf 2>/dev/null", check=False)
            if conf_raw:
                modem_conf = conf_raw
            cust_raw = adb.shell(f"cat {mp}/system-properties/cust.prop 2>/dev/null", check=False)
            cust_has_ims = all(f"{k}={v}" in cust_raw for k, v in IMS_CUST_PROPS)
        finally:
            adb.shell(f"umount {mp} 2>/dev/null || true", check=False)
        printer(tr.t("modem_diag_oem", slot=slot))
        printer(f"  modem.conf: {modem_conf!r}")
        printer(f"  cust.prop IMS overrides: {'YES' if cust_has_ims else 'NO'}")

    return ModemDiagnosis(
        efs_status=efs_status,
        efs_all_zero=efs_all_zero,
        pstore_present=pstore_present,
        panic_indicators=panic_indicators,
        modem_conf=modem_conf,
        cust_prop_has_ims=cust_has_ims,
    )


def restore_efs(adb: AdbClient, backup_dir: str, tr: Translator | None = None, printer=print) -> None:
    """Atomically restore modemst1, modemst2, fsg (and fsc if present) with MD5 verify."""
    tr = tr or Translator("en")
    missing = [n for n in EFS_PARTITIONS if not os.path.isfile(os.path.join(backup_dir, f"{n}.img"))]
    if missing:
        raise ModemError(tr.t("modem_efs_restore_missing", files=", ".join(missing)))

    targets: list[tuple[str, str, int, str]] = []
    parts_to_restore = list(EFS_PARTITIONS)
    if os.path.isfile(os.path.join(backup_dir, "fsc.img")) and adb.wait_for_partition("fsc", timeout_s=2.0):
        parts_to_restore.append("fsc")

    for name in parts_to_restore:
        local_img = os.path.join(backup_dir, f"{name}.img")
        sz, md5, _ = compute_file_hashes(local_img)
        if sz == 0:
            raise ModemError(tr.t("modem_efs_restore_missing", files=name))
        if name in EFS_PARTITIONS and (md5 == EFS_ALL_ZERO_2MIB_MD5 or file_is_all_zero(local_img)):
            raise ModemError(tr.t("modem_efs_restore_zero", name=name))
        if not adb.wait_for_partition(name, timeout_s=5.0):
            raise ModemError(tr.t("modem_efs_node_missing", name=name))
        dev = adb.part_path(name)
        dev_sz = adb.get_block_size(dev)
        if dev_sz != sz:
            raise ModemError(f"{name}: backup size {sz} B != device size {dev_sz} B")
        targets.append((name, local_img, sz, md5))

    printer(tr.t("modem_efs_restore_start", dir=backup_dir))
    for name, local_img, _, expected_md5 in targets:
        remote_tmp = f"/tmp/restore_{name}.img"
        dev = adb.part_path(name)
        adb.push(local_img, remote_tmp)
        try:
            adb.shell(f"dd if={shlex.quote(remote_tmp)} of={shlex.quote(dev)} bs=4096 conv=fsync")
            actual_md5 = adb.remote_md5(dev)
            if actual_md5 != expected_md5:
                raise ModemError(f"{name} MD5 mismatch after restore: {actual_md5} != {expected_md5}")
            printer(tr.t("live_md5_ok", name=name, md5=actual_md5))
        finally:
            adb.shell(f"rm -f {shlex.quote(remote_tmp)}", check=False)

    adb.shell("sync")
    printer(tr.t("modem_efs_restore_done"))


def rebuild_efs_unlock(
    adb: AdbClient,
    dev_info: DeviceInfo,
    backup_dir: str | None = None,
    tr: Translator | None = None,
    printer=print,
) -> str:
    """Zero modemst1, modemst2, and fsg atomically after backing up, clearing carrier NV lock."""
    tr = tr or Translator("en")
    if backup_dir is None:
        bres = run_full_backup(adb, dev_info, tr=tr, printer=printer)
        backup_dir = bres.out_dir
    else:
        missing = [n for n in EFS_PARTITIONS if not os.path.isfile(os.path.join(backup_dir, f"{n}.img"))]
        if missing:
            raise ModemError(tr.t("modem_efs_restore_missing", files=", ".join(missing)))

    for name in EFS_PARTITIONS:
        dev = adb.part_path(name)
        sz = adb.get_block_size(dev)
        if sz % SECTOR_SIZE != 0:
            raise ModemError(f"{name} size {sz} not aligned to {SECTOR_SIZE}")
        sectors = sz // SECTOR_SIZE
        adb.shell(f"dd if=/dev/zero of={shlex.quote(dev)} bs={SECTOR_SIZE} count={sectors} conv=fsync")

    adb.shell("sync")
    printer(tr.t("modem_rebuild_done"))
    return backup_dir


def patch_oem_ims(
    adb: AdbClient,
    slot: str = "a",
    modem_conf_value: str | None = None,
    tr: Translator | None = None,
    printer=print,
) -> int:
    """Mount oem_<slot> rw, add IMS/VoLTE properties to cust.prop, and optionally set modem.conf."""
    tr = tr or Translator("en")
    oem_dev = adb.part_path(f"oem_{slot}")
    mp = "/tmp/xz2c_oem_fix"
    adb.shell(f"umount {shlex.quote(oem_dev)} 2>/dev/null || true", check=False)
    adb.shell(f"mkdir -p {mp} && mount -t ext4 -o rw {shlex.quote(oem_dev)} {mp}")

    added = 0
    try:
        cust_remote = f"{mp}/system-properties/cust.prop"
        existing = adb.shell(f"cat {cust_remote} 2>/dev/null || true", check=False)
        merged, added = merge_cust_prop(existing)
        if added > 0:
            with tempfile.NamedTemporaryFile("w", encoding="utf-8", newline="\n", delete=False) as tf:
                tf.write(merged)
                tmp_local = tf.name
            try:
                adb.push(tmp_local, "/tmp/cust_prop_new")
                adb.shell(f"mkdir -p {mp}/system-properties && cp /tmp/cust_prop_new {cust_remote}")
                adb.shell(f"chmod 644 {cust_remote}")
            finally:
                os.remove(tmp_local)
                adb.shell("rm -f /tmp/cust_prop_new", check=False)
        printer(tr.t("modem_oem_patched", slot=slot, added=added))

        if modem_conf_value is not None:
            conf_remote = f"{mp}/modem-config/modem.conf"
            raw_bytes = modem_conf_value.encode("utf-8")
            with tempfile.NamedTemporaryFile("wb", delete=False) as tf:
                tf.write(raw_bytes)
                tmp_conf = tf.name
            try:
                adb.shell(f"[ -f {conf_remote} ] && cp {conf_remote} {conf_remote}.bak || true", check=False)
                adb.push(tmp_conf, "/tmp/modem_conf_new")
                adb.shell(f"mkdir -p {mp}/modem-config && cp /tmp/modem_conf_new {conf_remote}")
                adb.shell(f"chmod 644 {conf_remote}")
            finally:
                os.remove(tmp_conf)
                adb.shell("rm -f /tmp/modem_conf_new", check=False)
            printer(tr.t("modem_conf_updated", bytes=len(raw_bytes)))

        adb.shell("sync")
    finally:
        adb.shell(f"umount {mp}")
    return added
