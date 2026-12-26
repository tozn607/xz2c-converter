"""Bilingual CLI and interactive menu for xz2c-converter."""

from __future__ import annotations

import argparse
import os
import sys

from . import __version__
from .adb import AdbClient, AdbError, DeviceInfo
from .backup import BackupError, restore_gpt, run_full_backup
from .gpt import (
    MAX_SYSTEM_MIB,
    MIN_SYSTEM_MIB,
    PRESET_RECOMMENDED_MIB,
    PRESET_STANDARD_MIB,
    GptError,
)
from .i18n import SUPPORTED_LANGS, Translator
from .modem import ModemError, diagnose_modem, patch_oem_ims, rebuild_efs_unlock, restore_efs
from .workflow import WorkflowError, inspect_live_device, is_known_xz2c, resize_live, resize_offline


def _connect_and_check(serial: str | None, tr: Translator, auto_confirm: bool = False) -> tuple[AdbClient, DeviceInfo]:
    print(tr.t("adb_checking"))
    adb = AdbClient(serial=serial, tr=tr)
    info = adb.ensure_recovery_root()
    print(tr.t("device_info", model=info.model, device=info.device, product=info.product))
    if info.active_slot:
        inactive = "b" if info.active_slot == "a" else "a"
        print(tr.t("device_active_slot", active=info.active_slot, inactive=inactive))
    if not is_known_xz2c(info):
        print(tr.t("warn_prefix", msg=tr.t("device_warn_unknown", device=info.device or info.model)))
        if not auto_confirm:
            ans = input(tr.t("confirm_continue_unknown")).strip().lower()
            if ans not in ("y", "yes", "c", "co"):
                raise WorkflowError(tr.t("cancelled"))
    return adb, info


def _prompt_slot(tr: Translator) -> str:
    while True:
        val = input(tr.t("prompt_slot")).strip().lower()
        if val == "":
            return "a"
        if val in ("a", "b"):
            return val
        print(tr.t("invalid_slot"))


def _prompt_target_slot(tr: Translator) -> str:
    while True:
        val = input(tr.t("prompt_target_slot")).strip().lower()
        if val == "":
            return "both"
        if val in ("both", "tiny-b", "a", "b"):
            return val
        print(tr.t("invalid_target_slot"))


def _prompt_auto_mode(tr: Translator) -> str:
    print("\n" + tr.t("mode_header"))
    print(tr.t("mode_1"))
    print(tr.t("mode_2"))
    while True:
        sel = input(tr.t("mode_prompt")).strip()
        if sel in ("", "1"):
            return "both"
        if sel == "2":
            return "tiny-b"
        print(tr.t("invalid_choice"))


def _prompt_auto_size(sys_name: str, tr: Translator) -> int:
    print("\n" + tr.t("size_header"))
    for idx in ("1", "2", "3"):
        print(tr.t(f"size_{idx}"))
    while True:
        sel = input(tr.t("size_prompt")).strip()
        if sel in ("", "1"):
            return PRESET_RECOMMENDED_MIB
        if sel == "2":
            return PRESET_STANDARD_MIB
        if sel == "3":
            return _prompt_size(sys_name, tr)
        print(tr.t("invalid_choice"))


def _prompt_size(sys_name: str, tr: Translator) -> int:
    while True:
        val = input(tr.t("prompt_size", sys_name=sys_name, min_mib=MIN_SYSTEM_MIB, max_mib=MAX_SYSTEM_MIB)).strip()
        if val == "":
            return PRESET_RECOMMENDED_MIB
        if val.isdigit():
            sz = int(val)
            if MIN_SYSTEM_MIB <= sz <= MAX_SYSTEM_MIB:
                return sz
        print(tr.t("invalid_size", min_mib=MIN_SYSTEM_MIB, max_mib=MAX_SYSTEM_MIB))


def _modem_menu(serial: str | None, tr: Translator) -> None:
    while True:
        print("\n" + tr.t("modem_menu_title"))
        print(tr.t("modem_1"))
        print(tr.t("modem_2"))
        print(tr.t("modem_3"))
        print(tr.t("modem_4"))
        print(tr.t("modem_0"))
        ch = input(tr.t("prompt_choice")).strip()
        if ch == "0":
            return
        try:
            if ch == "1":
                adb, _ = _connect_and_check(serial, tr)
                slot = _prompt_slot(tr)
                diagnose_modem(adb, slot=slot, tr=tr)
            elif ch == "2":
                bdir = input(tr.t("rollback_prompt_dir")).strip()
                adb, _ = _connect_and_check(serial, tr)
                token = tr.t("confirm_token")
                if input(tr.t("rollback_confirm", token=token)).strip() == token:
                    restore_efs(adb, bdir, tr=tr)
                else:
                    print(tr.t("cancelled"))
            elif ch == "3":
                print(tr.t("warn_prefix", msg=tr.t("modem_rebuild_warn")))
                adb, info = _connect_and_check(serial, tr)
                token = tr.t("confirm_token")
                if input(tr.t("rollback_confirm", token=token)).strip() == token:
                    rebuild_efs_unlock(adb, info, tr=tr)
                else:
                    print(tr.t("cancelled"))
            elif ch == "4":
                adb, _ = _connect_and_check(serial, tr)
                slot = _prompt_slot(tr)
                patch_oem_ims(adb, slot=slot, tr=tr)
            else:
                print(tr.t("invalid_choice"))
        except (AdbError, BackupError, ModemError, WorkflowError) as exc:
            print(tr.t("err_prefix", msg=str(exc)))


def _rollback_menu(serial: str | None, tr: Translator) -> None:
    bdir = input(tr.t("rollback_prompt_dir")).strip()
    if not bdir or not os.path.isdir(bdir):
        print(tr.t("err_prefix", msg=f"Directory not found: {bdir}"))
        return
    what = input(tr.t("rollback_what")).strip()
    if what not in ("1", "2", "3"):
        print(tr.t("cancelled"))
        return
    token = tr.t("confirm_token")
    if input(tr.t("rollback_confirm", token=token)).strip() != token:
        print(tr.t("cancelled"))
        return
    adb, _ = _connect_and_check(serial, tr)
    if what in ("1", "3"):
        restore_gpt(adb, bdir, tr=tr)
    if what in ("2", "3"):
        restore_efs(adb, bdir, tr=tr)


def interactive_loop(serial: str | None, lang: str | None) -> int:
    tr = Translator(lang or "en")
    if lang is None:
        print(tr.t("choose_lang"))
        print("  1. English")
        print("  2. Tieng Viet")
        while True:
            sel = input("> ").strip()
            if sel in ("1", "en", ""):
                tr.set_lang("en")
                break
            if sel in ("2", "vi"):
                tr.set_lang("vi")
                break
            print(tr.t("invalid_choice"))

    while True:
        print("\n" + "=" * 48)
        print(tr.t("app_title", version=__version__))
        print("=" * 48)
        for idx in ("1", "2", "3", "4", "5", "6", "7", "0"):
            print(tr.t(f"menu_{idx}"))
        choice = input(tr.t("prompt_choice")).strip()

        if choice == "0":
            print(tr.t("bye"))
            return 0
        try:
            if choice == "1":
                adb, info = _connect_and_check(serial, tr)
                slot = _prompt_auto_mode(tr)
                sys_lbl = "system_a+b" if slot == "both" else "system_a+tiny_b"
                sz = _prompt_auto_size(sys_lbl, tr)
                resize_live(adb, info, slot=slot, target_mib=sz, tr=tr)
            elif choice == "2":
                adb, info = _connect_and_check(serial, tr)
                inspect_live_device(adb, info, tr=tr)
            elif choice == "3":
                adb, info = _connect_and_check(serial, tr)
                run_full_backup(adb, info, tr=tr)
            elif choice == "4":
                gpt_path = input(tr.t("prompt_gpt_file")).strip().strip('"')
                out_default = "gpt_out"
                out_dir = input(tr.t("prompt_out_dir", default=out_default)).strip() or out_default
                slot = _prompt_target_slot(tr)
                if slot == "both":
                    sys_lbl = "system_a+b"
                elif slot == "tiny-b":
                    sys_lbl = "system_a+tiny_b"
                else:
                    sys_lbl = f"system_{slot}"
                sz = _prompt_size(sys_lbl, tr)
                resize_offline(gpt_path, out_dir, sz, slot=slot, tr=tr)
            elif choice == "5":
                _modem_menu(serial, tr)
            elif choice == "6":
                _rollback_menu(serial, tr)
            elif choice == "7":
                tr.set_lang("vi" if tr.lang == "en" else "en")
            else:
                print(tr.t("invalid_choice"))
        except (AdbError, BackupError, GptError, ModemError, WorkflowError, OSError) as exc:
            print(tr.t("err_prefix", msg=str(exc)))


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="xz2c-converter",
        description="Xperia XZ2 Compact (Japanese -> Global ROM) partition & modem prep tool.",
    )
    ap.add_argument("--lang", choices=SUPPORTED_LANGS, default=None, help="UI language (en or vi)")
    ap.add_argument("--serial", default=None, help="ADB device serial")
    sub = ap.add_subparsers(dest="command")

    sub.add_parser("inspect", help="Inspect connected recovery device & GPT (read-only)")

    p_bk = sub.add_parser("backup", help="Full backup of GPT and critical partitions")
    p_bk.add_argument("--out-dir", default=None, help="Backup output directory")

    p_off = sub.add_parser("resize-offline", help="Generate resized GPTs & relocate.sh from gpt_head.bin")
    p_off.add_argument("--main", required=True, help="Path to gpt_head.bin")
    p_off.add_argument("--slot", choices=("both", "tiny-b", "a", "b"), default="both", help="Target system slot (default: both)")
    p_off.add_argument("--system-mib", type=int, default=PRESET_RECOMMENDED_MIB, help=f"Target MiB (default: {PRESET_RECOMMENDED_MIB})")
    p_off.add_argument("--out-dir", default="gpt_out", help="Output directory")

    p_live = sub.add_parser("resize-live", help="Guided live conversion in recovery")
    p_live.add_argument("--slot", choices=("both", "tiny-b", "a", "b"), default="both", help="Target system slot (default: both)")
    p_live.add_argument("--system-mib", type=int, default=PRESET_RECOMMENDED_MIB, help=f"Target MiB (default: {PRESET_RECOMMENDED_MIB})")
    p_live.add_argument("--out-dir", default=None, help="Output directory for generated GPT files")
    p_live.add_argument("--backup-dir", default=None, help="Directory for mandatory pre-resize backup")
    p_live.add_argument("--yes", action="store_true", help="Skip interactive confirmation prompts")

    p_rb = sub.add_parser("rollback", help="Restore GPT and/or EFS from backup directory")
    p_rb.add_argument("--backup-dir", required=True, help="Backup directory containing gpt_head.bin / EFS")
    p_rb.add_argument("--target", choices=("gpt", "efs", "both"), default="gpt", help="What to restore")
    p_rb.add_argument("--yes", action="store_true", help="Skip confirmation prompt")

    p_mod = sub.add_parser("modem", help="Modem & EFS diagnostics and repair")
    p_mod.add_argument("action", choices=("diagnose", "restore-efs", "rebuild-efs", "patch-oem"))
    p_mod.add_argument("--slot", choices=("a", "b"), default="a", help="Target OEM slot")
    p_mod.add_argument("--backup-dir", default=None, help="Backup directory for restore-efs / rebuild-efs")
    p_mod.add_argument("--modem-conf", default=None, help="Optional exact string to write to oem modem.conf")
    p_mod.add_argument("--yes", action="store_true", help="Skip confirmation prompt")

    return ap


def main(argv: list[str] | None = None) -> int:
    if sys.stdout and hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command is None:
        return interactive_loop(args.serial, args.lang)

    tr = Translator(args.lang or "en")
    try:
        if args.command == "resize-offline":
            resize_offline(args.main, args.out_dir, args.system_mib, slot=args.slot, tr=tr)
            return 0

        adb, info = _connect_and_check(args.serial, tr, auto_confirm=getattr(args, "yes", False))

        if args.command == "inspect":
            inspect_live_device(adb, info, tr=tr)
        elif args.command == "backup":
            run_full_backup(adb, info, out_dir=args.out_dir, tr=tr)
        elif args.command == "resize-live":
            resize_live(
                adb,
                info,
                slot=args.slot,
                target_mib=args.system_mib,
                out_dir=args.out_dir,
                backup_dir=args.backup_dir,
                auto_confirm=args.yes,
                tr=tr,
            )
        elif args.command == "rollback":
            token = tr.t("confirm_token")
            if not args.yes and input(tr.t("rollback_confirm", token=token)).strip() != token:
                print(tr.t("cancelled"))
                return 1
            if args.target in ("gpt", "both"):
                restore_gpt(adb, args.backup_dir, tr=tr)
            if args.target in ("efs", "both"):
                restore_efs(adb, args.backup_dir, tr=tr)
        elif args.command == "modem":
            if args.action == "diagnose":
                diagnose_modem(adb, slot=args.slot, tr=tr)
            elif args.action == "restore-efs":
                if not args.backup_dir:
                    raise ModemError("--backup-dir is required for restore-efs")
                restore_efs(adb, args.backup_dir, tr=tr)
            elif args.action == "rebuild-efs":
                token = tr.t("confirm_token")
                if not args.yes and input(tr.t("rollback_confirm", token=token)).strip() != token:
                    print(tr.t("cancelled"))
                    return 1
                rebuild_efs_unlock(adb, info, backup_dir=args.backup_dir, tr=tr)
            elif args.action == "patch-oem":
                patch_oem_ims(adb, slot=args.slot, modem_conf_value=args.modem_conf, tr=tr)
        return 0
    except (AdbError, BackupError, GptError, ModemError, WorkflowError, OSError) as exc:
        print(tr.t("err_prefix", msg=str(exc)), file=sys.stderr)
        return 1
