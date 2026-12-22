"""High-level guided workflows for xz2c-converter."""

from __future__ import annotations

import os
import shlex
import tempfile

from .adb import AdbClient, DeviceInfo
from .backup import BackupResult, restore_gpt, run_full_backup
from .gpt import (
    GPT_DUMP_SECTORS,
    SECTOR_SIZE,
    GptTable,
    ResizeResult,
    build_resized_tables,
    sectors_to_mib,
    write_resize_artifacts,
)
from .i18n import Translator

KNOWN_XZ2C_TOKENS = ("apollo", "xz2c", "xz2 compact", "so-05k", "sov37", "702so", "h8314", "h8324")
VERIFY_SHIFTED_PARTS = ("modemst1", "modemst2", "fsg", "fsc", "keystore", "frp", "misc")


class WorkflowError(RuntimeError):
    """Raised when a workflow aborts due to validation or device failure."""


def is_known_xz2c(dev_info: DeviceInfo) -> bool:
    hay = f"{dev_info.model} {dev_info.device} {dev_info.product}".lower()
    return any(tok in hay for tok in KNOWN_XZ2C_TOKENS)


def inspect_live_device(adb: AdbClient, dev_info: DeviceInfo, tr: Translator, printer=print) -> None:
    """Print device info, sda geometry, and current GPT layout (read-only)."""
    printer(tr.t("device_info", model=dev_info.model, device=dev_info.device, product=dev_info.product))
    if dev_info.active_slot:
        inactive = "b" if dev_info.active_slot == "a" else "a"
        printer(tr.t("device_active_slot", active=dev_info.active_slot, inactive=inactive))
    sda_bytes = adb.get_block_size("/dev/block/sda")
    sda_sectors = sda_bytes // SECTOR_SIZE
    printer(tr.t("backup_sda_geom", bytes=sda_bytes, sectors=sda_sectors))

    with tempfile.NamedTemporaryFile(suffix=".bin", delete=False) as tf:
        tmp_gpt = tf.name
    try:
        adb.read_binary_dd(
            f"dd if=/dev/block/sda bs={SECTOR_SIZE} count={GPT_DUMP_SECTORS} 2>/dev/null",
            tmp_gpt,
            expected_bytes=GPT_DUMP_SECTORS * SECTOR_SIZE,
        )
        with open(tmp_gpt, "rb") as f:
            g = GptTable(f.read(), 0, "live-gpt", tr=tr)
        hok, aok = g.check()
        printer(tr.t("gpt_crc_status", hcrc="OK" if hok else "BAD", acrc="OK" if aok else "BAD"))
        for p in g.entries():
            if p["name"] in ("system_a", "system_b", "userdata", "rddata", "oem_a", "oem_b", "modem_a", "modem_b"):
                printer(
                    f"  {p['name']:<12} #{p['num']:<3} {p['start']:>9}..{p['end']:<9} "
                    f"{sectors_to_mib(p['end'] - p['start'] + 1):>6} MiB"
                )
    finally:
        if os.path.exists(tmp_gpt):
            os.remove(tmp_gpt)


def resize_offline(
    gpt_head_path: str,
    out_dir: str,
    target_mib: int,
    slot: str = "a",
    tr: Translator | None = None,
    printer=print,
) -> tuple[ResizeResult, dict[str, str]]:
    """Generate resized GPTs and relocate.sh from a local gpt_head.bin."""
    tr = tr or Translator("en")
    with open(gpt_head_path, "rb") as f:
        raw_main = f.read()
    res = build_resized_tables(raw_main, target_mib, slot=slot, tr=tr)
    for line in res.report_lines:
        printer(line)
    paths = write_resize_artifacts(out_dir, res)
    printer(tr.t("offline_saved", out_dir=out_dir))
    return res, paths


def resize_live(
    adb: AdbClient,
    dev_info: DeviceInfo,
    slot: str,
    target_mib: int,
    out_dir: str | None = None,
    backup_dir: str | None = None,
    auto_confirm: bool = False,
    allow_zero_efs: bool = False,
    tr: Translator | None = None,
    printer=print,
    input_fn=input,
) -> ResizeResult:
    """Execute full guided live conversion in recovery."""
    tr = tr or Translator("en")
    token = tr.t("confirm_token")

    if slot == "tiny-b":
        printer(tr.t("tiny_b_warn"))
    elif dev_info.active_slot and slot == dev_info.active_slot:
        inactive = "b" if slot == "a" else "a"
        printer(tr.t("warn_prefix", msg=tr.t("live_warn_active_only", active=slot, inactive=inactive)))

    printer(tr.t("live_step_backup"))
    bres: BackupResult = run_full_backup(adb, dev_info, out_dir=backup_dir, tr=tr, printer=printer)
    if not bres.efs_healthy and not allow_zero_efs:
        printer(tr.t("live_warn_efs"))
        if auto_confirm or input_fn(tr.t("live_confirm_continue", token=token)).strip() != token:
            raise WorkflowError(tr.t("cancelled"))

    printer(tr.t("live_step_gpt"))
    head_path = os.path.join(bres.out_dir, "gpt_head.bin")
    with open(head_path, "rb") as f:
        raw_main = f.read()
    res = build_resized_tables(raw_main, target_mib, slot=slot, disk_sectors=bres.sda_sectors, tr=tr)

    if out_dir is None:
        out_dir = os.path.join(bres.out_dir, "gpt_resized")
    paths = write_resize_artifacts(out_dir, res)

    printer(tr.t("live_summary_title"))
    for line in res.report_lines:
        printer(line)
    if not auto_confirm:
        if input_fn(tr.t("rollback_confirm", token=token)).strip() != token:
            raise WorkflowError(tr.t("cancelled"))

    printer(tr.t("live_step_flash_gpt"))
    adb.unmount_sda_partitions()
    adb.push(paths["main"], "/tmp/gpt_main_new.bin")
    adb.push(paths["backup"], "/tmp/gpt_backup_new.bin")
    try:
        adb.shell(
            f"dd if=/tmp/gpt_main_new.bin of=/dev/block/sda bs={SECTOR_SIZE} count={res.main_count} conv=fsync"
        )
        adb.shell(
            f"dd if=/tmp/gpt_backup_new.bin of=/dev/block/sda bs={SECTOR_SIZE} seek={res.seek_lba} count={res.backup_count} conv=fsync"
        )
        ok, out = adb.reread_partition_table()
        if not ok:
            printer(tr.t("warn_prefix", msg=out))
            printer(tr.t("live_busy_hint"))
            raise WorkflowError(tr.t("live_busy_hint"))
    finally:
        adb.shell("rm -f /tmp/gpt_main_new.bin /tmp/gpt_backup_new.bin", check=False)

    printer(tr.t("live_step_relocate"))
    adb.push(paths["relocate"], "/tmp/relocate.sh")
    try:
        rel_out = adb.shell("sh /tmp/relocate.sh")
        printer(rel_out.rstrip())
    finally:
        adb.shell("rm -f /tmp/relocate.sh", check=False)

    if "FAIL=0" not in rel_out or "RELOCATE_DONE" not in rel_out:
        raise WorkflowError(tr.t("live_relocate_fail"))

    printer(tr.t("live_step_verify"))
    mismatch = False
    for name in VERIFY_SHIFTED_PARTS:
        meta = bres.files.get(name)
        if not meta or not adb.partition_exists(name):
            continue
        actual_md5 = adb.remote_md5(adb.part_path(name))
        if actual_md5 != meta["md5"]:
            printer(tr.t("live_md5_mismatch", name=name, exp=meta["md5"], got=actual_md5))
            mismatch = True
        else:
            printer(tr.t("live_md5_ok", name=name, md5=actual_md5))

    if mismatch:
        printer(tr.t("live_md5_abort"))
        if not auto_confirm and input_fn(tr.t("live_offer_rollback")).strip().lower() in ("y", "yes", "c", "co"):
            restore_gpt(adb, bres.out_dir, tr=tr, printer=printer)
        raise WorkflowError(tr.t("live_md5_abort"))

    printer(tr.t("live_step_userdata"))
    adb.wait_for_partition("userdata", timeout_s=6.0)
    ud_dev = adb.part_path("userdata")
    adb.shell(f"mke2fs -t ext4 -F -F {shlex.quote(ud_dev)}")
    if slot in ("both", "tiny-b"):
        sa_bytes = adb.get_block_size(adb.part_path("system_a"))
        sb_bytes = adb.get_block_size(adb.part_path("system_b"))
        printer(tr.t("ok_prefix", msg=f"system_a = {sa_bytes // 1048576} MiB, system_b = {sb_bytes // 1048576} MiB"))
        printer(tr.t("live_complete"))
        if slot == "tiny-b":
            printer(tr.t("live_next_fastboot_tiny_b"))
        else:
            printer(tr.t("live_next_fastboot_both", active=dev_info.active_slot or "a"))
    else:
        sys_bytes = adb.get_block_size(adb.part_path(res.sys_name))
        printer(tr.t("ok_prefix", msg=f"{res.sys_name} = {sys_bytes // 1048576} MiB"))
        printer(tr.t("live_complete"))
        printer(tr.t("live_next_fastboot", slot=slot))
    return res
