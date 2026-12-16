"""Pre-operation partition backup, EFS sanity check, and GPT rollback.

Partition list and EFS all-zero detection are adapted from
XZ2C-tutorial-tools_v1.0 by zywro (https://github.com/Ray9426).
"""

from __future__ import annotations

import hashlib
import json
import os
import shlex
from dataclasses import dataclass
from datetime import datetime

from .adb import AdbClient, AdbError, DeviceInfo
from .gpt import GPT_DUMP_SECTORS, SECTOR_SIZE, GptTable
from .i18n import Translator

CRITICAL_PARTITIONS = (
    "TA",
    "persist",
    "xflkeystore",
    "xflkeystorebak",
    "modemst1",
    "modemst2",
    "fsg",
    "fsc",
    "LTALabel",
    "keystore",
    "frp",
    "misc",
    "boot_a",
    "boot_b",
    "vbmeta_a",
    "vbmeta_b",
    "dtbo_a",
    "dtbo_b",
    "modem_a",
    "modem_b",
    "oem_a",
    "oem_b",
)

EFS_PARTITIONS = ("modemst1", "modemst2", "fsg")
EFS_ALL_ZERO_2MIB_MD5 = "b2d1236c286a3c0704224fe4105eca49"


class BackupError(RuntimeError):
    """Raised when backup or rollback validation fails."""


@dataclass
class BackupResult:
    out_dir: str
    manifest_path: str
    sda_bytes: int
    sda_sectors: int
    gpt_tail_skip: int
    files: dict[str, dict]
    efs_healthy: bool
    zero_efs_parts: list[str]


def compute_file_hashes(path: str) -> tuple[int, str, str]:
    """Return (size_bytes, md5_hex, sha256_hex) for a file."""
    md5 = hashlib.md5()
    sha = hashlib.sha256()
    size = 0
    with open(path, "rb") as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            size += len(chunk)
            md5.update(chunk)
            sha.update(chunk)
    return size, md5.hexdigest(), sha.hexdigest()


def file_is_all_zero(path: str) -> bool:
    """Return True if file exists and contains only NUL bytes."""
    if not os.path.isfile(path):
        return False
    size = 0
    with open(path, "rb") as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            size += len(chunk)
            if chunk.strip(b"\x00"):
                return False
    return size > 0


def check_efs_files_health(backup_dir: str) -> tuple[bool, list[str]]:
    """Inspect backed-up modemst1/modemst2/fsg for all-zero corruption."""
    zero_parts: list[str] = []
    md5s: list[str] = []
    for name in EFS_PARTITIONS:
        p = os.path.join(backup_dir, f"{name}.img")
        if not os.path.isfile(p):
            zero_parts.append(name)
            continue
        _, md5, _ = compute_file_hashes(p)
        md5s.append(md5)
        if md5 == EFS_ALL_ZERO_2MIB_MD5 or file_is_all_zero(p):
            zero_parts.append(name)

    if len(md5s) == len(EFS_PARTITIONS) and len(set(md5s)) == 1 and not zero_parts:
        zero_parts.extend(EFS_PARTITIONS)
    return (len(zero_parts) == 0), zero_parts


def run_full_backup(
    adb: AdbClient,
    dev_info: DeviceInfo,
    out_dir: str | None = None,
    tr: Translator | None = None,
    printer=print,
) -> BackupResult:
    """Dump GPT head/tail and all present critical partitions with checksums."""
    tr = tr or Translator("en")
    if out_dir is None:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        out_dir = os.path.join(os.getcwd(), "backups", f"xz2c_backup_{stamp}")
    os.makedirs(out_dir, exist_ok=True)
    printer(tr.t("backup_start", out_dir=out_dir))

    sda_bytes = adb.get_block_size("/dev/block/sda")
    if sda_bytes % SECTOR_SIZE != 0:
        raise BackupError(tr.t("backup_sda_invalid", bytes=sda_bytes))
    sda_sectors = sda_bytes // SECTOR_SIZE
    gpt_tail_skip = sda_sectors - GPT_DUMP_SECTORS
    printer(tr.t("backup_sda_geom", bytes=sda_bytes, sectors=sda_sectors))

    expected_gpt_bytes = GPT_DUMP_SECTORS * SECTOR_SIZE
    head_path = os.path.join(out_dir, "gpt_head.bin")
    tail_path = os.path.join(out_dir, "gpt_tail.bin")

    adb.read_binary_dd(
        f"dd if=/dev/block/sda bs={SECTOR_SIZE} count={GPT_DUMP_SECTORS} 2>/dev/null",
        head_path,
        expected_bytes=expected_gpt_bytes,
    )
    adb.read_binary_dd(
        f"dd if=/dev/block/sda bs={SECTOR_SIZE} skip={gpt_tail_skip} count={GPT_DUMP_SECTORS} 2>/dev/null",
        tail_path,
        expected_bytes=expected_gpt_bytes,
    )

    with open(head_path, "rb") as f:
        head_raw = f.read()
    hok, aok = GptTable(head_raw, 0, "gpt_head", tr=tr).check()
    if not (hok and aok):
        raise BackupError(tr.t("gpt_crc_failed"))
    printer(tr.t("backup_gpt_done", size=expected_gpt_bytes))

    files_meta: dict[str, dict] = {}
    for fname in ("gpt_head.bin", "gpt_tail.bin"):
        sz, md5, sha = compute_file_hashes(os.path.join(out_dir, fname))
        files_meta[fname] = {"size": sz, "md5": md5, "sha256": sha}

    for part in CRITICAL_PARTITIONS:
        if not adb.partition_exists(part):
            printer(tr.t("backup_part_skip", name=part))
            continue
        dev_path = adb.part_path(part)
        img_name = f"{part}.img"
        img_path = os.path.join(out_dir, img_name)
        try:
            adb.read_partition_to_file(dev_path, img_path)
            sz, md5, sha = compute_file_hashes(img_path)
            if sz == 0:
                os.remove(img_path)
                printer(tr.t("backup_part_skip", name=part))
                continue
            files_meta[part] = {"file": img_name, "size": sz, "md5": md5, "sha256": sha}
            printer(tr.t("backup_part_ok", name=part, size=sz, md5=md5))
        except AdbError:
            if os.path.exists(img_path):
                os.remove(img_path)
            printer(tr.t("backup_part_skip", name=part))

    efs_healthy, zero_efs = check_efs_files_health(out_dir)
    if efs_healthy:
        printer(tr.t("backup_efs_ok"))
    else:
        printer(tr.t("backup_efs_zero", parts=", ".join(zero_efs)))

    manifest = {
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "device": {
            "serial": dev_info.serial,
            "model": dev_info.model,
            "device": dev_info.device,
            "product": dev_info.product,
        },
        "sda_bytes": sda_bytes,
        "sda_sectors": sda_sectors,
        "gpt_tail_skip": gpt_tail_skip,
        "efs_healthy": efs_healthy,
        "zero_efs_parts": zero_efs,
        "files": files_meta,
    }
    manifest_path = os.path.join(out_dir, "manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    printer(tr.t("backup_manifest_saved", manifest=manifest_path))

    return BackupResult(
        out_dir=out_dir,
        manifest_path=manifest_path,
        sda_bytes=sda_bytes,
        sda_sectors=sda_sectors,
        gpt_tail_skip=gpt_tail_skip,
        files=files_meta,
        efs_healthy=efs_healthy,
        zero_efs_parts=zero_efs,
    )


def restore_gpt(adb: AdbClient, backup_dir: str, tr: Translator | None = None, printer=print) -> None:
    """Restore gpt_head.bin and gpt_tail.bin from backup_dir after strict geometry checks."""
    tr = tr or Translator("en")
    expected_gpt_bytes = GPT_DUMP_SECTORS * SECTOR_SIZE
    head_path = os.path.join(backup_dir, "gpt_head.bin")
    tail_path = os.path.join(backup_dir, "gpt_tail.bin")

    for name, path in (("gpt_head.bin", head_path), ("gpt_tail.bin", tail_path)):
        if not os.path.isfile(path):
            raise BackupError(tr.t("backup_gpt_size_err", name=name, got=0, exp=expected_gpt_bytes))
        got = os.path.getsize(path)
        if got != expected_gpt_bytes:
            raise BackupError(tr.t("backup_gpt_size_err", name=name, got=got, exp=expected_gpt_bytes))

    with open(head_path, "rb") as f:
        g = GptTable(f.read(), 0, "gpt_head", tr=tr)
    hok, aok = g.check()
    if not (hok and aok):
        raise BackupError(tr.t("gpt_crc_failed"))

    sda_bytes = adb.get_block_size("/dev/block/sda")
    if sda_bytes % SECTOR_SIZE != 0:
        raise BackupError(tr.t("backup_sda_invalid", bytes=sda_bytes))
    sda_sectors = sda_bytes // SECTOR_SIZE
    if g.backup != sda_sectors - 1:
        raise BackupError(tr.t("gpt_disk_mismatch", backup_lba=g.backup, disk_sectors=sda_sectors))

    tail_skip = sda_sectors - GPT_DUMP_SECTORS
    manifest_path = os.path.join(backup_dir, "manifest.json")
    if os.path.isfile(manifest_path):
        with open(manifest_path, "r", encoding="utf-8") as f:
            manifest = json.load(f)
        if manifest.get("sda_sectors") and manifest["sda_sectors"] != sda_sectors:
            raise BackupError(
                tr.t("gpt_disk_mismatch", backup_lba=manifest["sda_sectors"] - 1, disk_sectors=sda_sectors)
            )

    printer(tr.t("rollback_gpt_start", dir=backup_dir))
    adb.unmount_sda_partitions()
    adb.push(head_path, "/tmp/gpt_head_restore.bin")
    adb.push(tail_path, "/tmp/gpt_tail_restore.bin")
    try:
        adb.shell(
            f"dd if=/tmp/gpt_head_restore.bin of=/dev/block/sda bs={SECTOR_SIZE} count={GPT_DUMP_SECTORS} conv=fsync"
        )
        adb.shell(
            f"dd if=/tmp/gpt_tail_restore.bin of=/dev/block/sda bs={SECTOR_SIZE} skip=0 seek={tail_skip} count={GPT_DUMP_SECTORS} conv=fsync"
        )
        ok, out = adb.reread_partition_table()
        if not ok:
            printer(tr.t("warn_prefix", msg=out))
    finally:
        adb.shell("rm -f /tmp/gpt_head_restore.bin /tmp/gpt_tail_restore.bin", check=False)
    printer(tr.t("rollback_gpt_done"))
