"""English and Vietnamese localization for xz2c-converter."""

from __future__ import annotations

SUPPORTED_LANGS = ("en", "vi")

STRINGS: dict[str, dict[str, str]] = {
    "en": {
        "app_title": "XZ2C Converter v{version} (Japanese -> Global ROM Prep)",
        "app_subtitle": "For unlocked Xperia XZ2 Compact (SO-05K / SOV37 / 702SO / apollo) in TWRP / Lineage Recovery",
        "choose_lang": "Select language / Chon ngon ngu:",
        "lang_en": "English",
        "lang_vi": "Tieng Viet",
        "invalid_choice": "Invalid choice. Please try again.",
        "menu_header": "Main Menu",
        "menu_1": "1. Auto Convert (Backup + Resize + Move Data + Format userdata)",
        "menu_2": "2. Check Phone & Partition Sizes (Read-only)",
        "menu_3": "3. Backup Only (GPT + EFS + Critical Partitions)",
        "menu_4": "4. Offline GPT Generator (From local gpt_head.bin)",
        "menu_5": "5. Fix Modem / EFS / VoLTE",
        "menu_6": "6. Restore Backup (Rollback GPT / EFS)",
        "menu_7": "7. Switch Language (EN / VI)",
        "menu_0": "0. Exit",
        "prompt_choice": "Enter choice: ",
        "press_enter": "Press Enter to continue...",
        "bye": "Exiting.",
        "cancelled": "Operation cancelled.",
        "err_prefix": "[ERROR] {msg}",
        "warn_prefix": "[WARN] {msg}",
        "ok_prefix": "[OK] {msg}",
        "info_prefix": "[INFO] {msg}",

        # ADB / Recovery
        "adb_not_found": "adb executable not found. Install Android platform-tools or set XZ2C_ADB.",
        "adb_checking": "Checking recovery connection...",
        "adb_no_device": "No device in recovery mode found. Boot into TWRP or Lineage Recovery and connect USB.",
        "adb_multiple_devices": "Multiple devices connected. Disconnect extras or pass --serial.",
        "adb_not_root": "Recovery shell is not running as root (uid={uid}). Enable ADB root or use TWRP.",
        "adb_byname_missing": "Could not locate /dev/block/.../by-name directory on device.",
        "device_info": "Device: model={model}, device={device}, product={product}",
        "device_active_slot": "Active slot: {active} (adb sideload / recovery OTA flashes to inactive slot: {inactive})",
        "device_warn_unknown": "Device '{device}' does not look like XZ2 Compact (apollo/xz2c/SO-05K/SOV37/702SO/H8314/H8324).",
        "confirm_continue_unknown": "Continue anyway? (yes/no): ",

        # GPT
        "gpt_bad_sig": "EFI PART signature not found; invalid GPT file.",
        "gpt_incomplete_arr": "Partition array incomplete: need {need} B, got {got} B.",
        "gpt_crc_status": "GPT CRC: header={hcrc} / array={acrc}",
        "gpt_crc_failed": "GPT CRC verification failed; dump may be corrupt. Aborting.",
        "gpt_missing_parts": "Missing {sys_name} or userdata; not an XZ2C GPT.",
        "gpt_bad_order": "{sys_name} is located after userdata; unsupported layout.",
        "gpt_same_size": "Target size {target} MiB matches current {current} MiB; no change needed.",
        "gpt_no_shrink": (
            "Shrinking is refused: userdata's new start would overwrite preceding partitions. "
            "Use GPT rollback to restore the original layout."
        ),
        "gpt_no_moved": "No partitions found between {sys_name} and userdata; unsupported layout.",
        "gpt_disk_mismatch": "GPT backup LBA ({backup_lba}) does not match device sectors ({disk_sectors}).",
        "gpt_overlap": "Overlap between {a} and {b}",
        "gpt_oob": "Out of bounds: {name}",
        "gpt_neg": "Negative size: {name}",
        "gpt_userdata_small": "Remaining userdata too small: {mib} MiB (minimum 1024 MiB).",
        "gpt_validation_fail": "Layout validation failed: {errs}",
        "gpt_self_check_fail": "Generated GPT failed internal CRC self-check.",
        "gpt_resize_summary": "{sys_name}: {cur} -> {target} MiB ({delta_sign}{delta_mib} MiB), {moved_count} partitions shifted, userdata -> {ud_new} MiB",
        "gpt_disjoint_yes": "Relocation is disjoint (old data remains intact if GPT is rolled back).",
        "gpt_disjoint_no": "Relocation has small-delta overlap; reverse-chunked copy generated. Keep full backup!",

        # Backup & Rollback
        "backup_start": "Starting full backup to: {out_dir}",
        "backup_sda_geom": "Disk /dev/block/sda: {bytes} bytes ({sectors} sectors, 4096 B/sector)",
        "backup_sda_invalid": "Invalid sda size {bytes}: not a multiple of 4096.",
        "backup_gpt_done": "Backed up gpt_head.bin and gpt_tail.bin ({size} B each).",
        "backup_gpt_size_err": "GPT dump size mismatch: {name} is {got} B (expected {exp} B).",
        "backup_part_ok": "  Backed up {name:<15} ({size} B, md5={md5})",
        "backup_part_skip": "  Skipped  {name:<15} (not present or empty)",
        "backup_efs_ok": "EFS sanity check passed (modemst1/modemst2/fsg are non-zero and distinct).",
        "backup_efs_zero": "CRITICAL: EFS partitions ({parts}) are ALL-ZERO! Modem is corrupt. Restore EFS or stop before resizing!",
        "backup_manifest_saved": "Backup complete. Manifest saved: {manifest}",
        "rollback_prompt_dir": "Enter backup directory path: ",
        "rollback_what": "What to restore? [1] GPT only  [2] EFS only  [3] Both GPT + EFS  [0] Cancel: ",
        "rollback_gpt_start": "Restoring GPT head & tail from {dir}...",
        "rollback_gpt_done": "GPT restored and partition table re-read.",
        "rollback_confirm": "Type '{token}' to confirm flashing/restoring to device: ",
        "confirm_token": "YES",

        # Live & Offline Resize
        "prompt_gpt_file": "Path to gpt_head.bin: ",
        "prompt_out_dir": "Output directory [{default}]: ",
        "prompt_slot": "Select target slot [a = system_a (default), b = system_b]: ",
        "prompt_target_slot": "Select target slot [both = system_a + system_b (default), tiny-b = 64 MiB B, a, b]: ",
        "prompt_size": "Target {sys_name} size in MiB [6144 = recommended (default), 8192 = heavy GSI, {min_mib}..{max_mib}]: ",
        "preset_header": "Choose a partition layout:",
        "preset_1": "  1. Recommended  - 6 GiB on both slots (~46 GiB free) [Default, OTA & sideload work]",
        "preset_2": "  2. Heavy GSI    - 8 GiB on both slots (~42 GiB free) [For large OEM-port GSIs]",
        "preset_3": "  3. Max Storage  - 8 GiB slot A + tiny 64 MiB slot B (~49 GiB free) [Advanced]",
        "preset_4": "  4. Custom       - Choose slot (both / a / b / tiny-b) and exact MiB",
        "preset_prompt": "Enter choice [1]: ",
        "tiny_b_warn": (
            "WARNING (Max Storage / tiny-b): system_b will be shrunk to 64 MiB.\n"
            "  - In-OS OTA updates will NOT work.\n"
            "  - Before every 'adb sideload' to flash system_a, you MUST run 'fastboot set_active b' first,\n"
            "    boot recovery on slot B, and then sideload (which flashes inactive system_a)."
        ),
        "live_next_fastboot_tiny_b": (
            "  system_a is resized and system_b is now 64 MiB.\n"
            "  IMPORTANT: Before using 'adb sideload' to flash system_a, run: fastboot set_active b\n"
            "  If flashing directly via fastboot:\n"
            "  fastboot flash vbmeta_a vbmeta.img --disable-verity --disable-verification\n"
            "  fastboot flash boot_a boot.img"
        ),
        "invalid_slot": "Invalid slot. Enter 'a' or 'b'.",
        "invalid_target_slot": "Invalid slot. Enter 'both', 'tiny-b', 'a', or 'b'.",
        "invalid_size": "Size must be an integer between {min_mib} and {max_mib}.",
        "live_warn_active_only": (
            "You selected ONLY the active slot ({active}). In Lineage Recovery / TWRP, 'adb sideload' flashes to the "
            "INACTIVE slot ({inactive}), so flashing a large ROM via sideload will still fail! Recommended: 'both' or '{inactive}'."
        ),
        "live_warn_efs": "EFS is all-zero. Proceeding with resize is unsafe unless you intend to rebuild EFS later.",
        "live_confirm_continue": "Continue anyway? Type '{token}' to proceed: ",
        "live_summary_title": "--- Conversion Plan ---",
        "live_step_backup": "[1/6] Creating mandatory pre-resize backup...",
        "live_step_gpt": "[2/6] Computing new GPT tables and relocation script...",
        "live_step_flash_gpt": "[3/6] Unmounting partitions and writing new GPT tables...",
        "live_step_relocate": "[4/6] Running relocate.sh (moving shifted partition data)...",
        "live_step_verify": "[5/6] Verifying critical partition MD5s against pre-resize backup...",
        "live_step_userdata": "[6/6] Formatting userdata as ext4...",
        "live_busy_hint": "Device or resource busy while re-reading GPT. Reboot into recovery and run relocate.sh before booting Android!",
        "live_relocate_fail": "relocate.sh did NOT report FAIL=0 and RELOCATE_DONE! Do NOT reboot into Android.",
        "live_md5_ok": "  MD5 verified {name:<12}: {md5}",
        "live_md5_mismatch": "  MD5 MISMATCH on {name}: expected {exp}, got {got}!",
        "live_md5_abort": "Critical partition MD5 mismatch detected! Offering immediate GPT rollback...",
        "live_offer_rollback": "Roll back GPT to pre-resize backup now? (yes/no): ",
        "live_complete": "Conversion complete! Next steps in fastboot:",
        "live_next_fastboot": (
            "  fastboot flash vbmeta_{slot} vbmeta.img --disable-verity --disable-verification\n"
            "  fastboot flash boot_{slot} boot.img\n"
            "  (Then flash your global ROM / GSI and reboot)"
        ),
        "live_next_fastboot_both": (
            "  Both system_a and system_b are resized; 'adb sideload' in recovery now works on either slot.\n"
            "  If flashing via fastboot:\n"
            "  fastboot flash vbmeta_a vbmeta.img --disable-verity --disable-verification\n"
            "  fastboot flash vbmeta_b vbmeta.img --disable-verity --disable-verification\n"
            "  fastboot flash boot_{active} boot.img"
        ),
        "offline_saved": "Generated files in {out_dir}:\n  - gpt_main_new.bin\n  - gpt_backup_new.bin\n  - relocate.sh\n  - flash_commands.txt",

        # Modem & EFS
        "modem_menu_title": "Modem & EFS Repair / Diagnostics",
        "modem_1": "1. Diagnose Modem, EFS, pstore panic log, and OEM config",
        "modem_2": "2. Restore EFS (modemst1 + modemst2 + fsg) from Backup",
        "modem_3": "3. Rebuild EFS (Clear Japanese carrier NV lock -> enable autoselect)",
        "modem_4": "4. Patch OEM cust.prop for IMS / VoLTE overrides",
        "modem_0": "0. Back",
        "modem_diag_efs": "EFS partition status:",
        "modem_diag_pstore": "pstore console-ramoops-0 check:",
        "modem_pstore_none": "  No console-ramoops-0 found (or no recent kernel panic).",
        "modem_pstore_panic": "  Detected panic indicators: {indicators}",
        "modem_pstore_clean": "  No known modem/AVB panic keywords found in console-ramoops-0.",
        "modem_diag_oem": "OEM ({slot}) config:",
        "modem_efs_restore_start": "Restoring EFS (modemst1, modemst2, fsg) from {dir}...",
        "modem_efs_restore_missing": "Missing or invalid EFS backup file(s): {files}. Refusing partial EFS restore.",
        "modem_efs_node_missing": (
            "Partition node '{name}' is not available in recovery yet (common right after restoring GPT). "
            "Reboot back into recovery and run EFS-only restore (Option 6 -> 2)."
        ),
        "modem_efs_restore_zero": "Backup file {name} is all-zero! Refusing to flash corrupt EFS.",
        "modem_efs_restore_done": "All EFS partitions restored and MD5-verified.",
        "modem_rebuild_warn": (
            "EFS Rebuild clears modemst1, modemst2, and fsg simultaneously so the modem rebuilds NV "
            "from scratch and runs carrier autoselect (IMEI in TA is preserved). "
            "A fresh backup will be taken first."
        ),
        "modem_rebuild_done": "EFS cleared atomically. Reboot to Android so the modem rebuilds EFS.",
        "modem_oem_patched": "OEM cust.prop updated on oem_{slot} ({added} properties added).",
        "modem_conf_updated": "OEM modem.conf updated ({bytes} bytes, no padding).",
    },
    "vi": {
        "app_title": "XZ2C Converter v{version} (Chuyen doi XZ2 Compact Nhat -> Quoc te)",
        "app_subtitle": "Danh cho Xperia XZ2 Compact da mo khoa bootloader (SO-05K / SOV37 / 702SO / apollo) trong TWRP / Lineage Recovery",
        "choose_lang": "Select language / Chon ngon ngu:",
        "lang_en": "English",
        "lang_vi": "Tieng Viet",
        "invalid_choice": "Lua chon khong hop le. Vui long thu lai.",
        "menu_header": "Menu Chinh",
        "menu_1": "1. Chuyen doi Tu dong (Sao luu + Mo rong + Chuyen du lieu + Format userdata)",
        "menu_2": "2. Kiem tra Dien thoai & Phan vung (Chi doc)",
        "menu_3": "3. Chi Sao luu (GPT + EFS + Phan vung quan trong)",
        "menu_4": "4. Tao GPT Offline (Tu file gpt_head.bin co san)",
        "menu_5": "5. Sua loi Modem / EFS / VoLTE",
        "menu_6": "6. Khoi phuc Ban sao luu (Rollback GPT / EFS)",
        "menu_7": "7. Doi Ngon ngu (EN / VI)",
        "menu_0": "0. Thoat",
        "prompt_choice": "Nhap lua chon: ",
        "press_enter": "Nhan Enter de tiep tuc...",
        "bye": "Da thoat.",
        "cancelled": "Da huy thao tac.",
        "err_prefix": "[LOI] {msg}",
        "warn_prefix": "[CANH BAO] {msg}",
        "ok_prefix": "[OK] {msg}",
        "info_prefix": "[THONG TIN] {msg}",

        # ADB / Recovery
        "adb_not_found": "Khong tim thay adb. Hay cai Android platform-tools hoac dat bien XZ2C_ADB.",
        "adb_checking": "Dang kiem tra ket noi recovery...",
        "adb_no_device": "Khong tim thay thiet bi o che do recovery. Hay vao TWRP hoac Lineage Recovery va cam cap USB.",
        "adb_multiple_devices": "Phat hien nhieu thiet bi. Hay rut bot hoac dung --serial.",
        "adb_not_root": "Recovery shell khong co quyen root (uid={uid}). Hay bat ADB root hoac dung TWRP.",
        "adb_byname_missing": "Khong tim thay thu muc /dev/block/.../by-name tren thiet bi.",
        "device_info": "Thiet bi: model={model}, device={device}, product={product}",
        "device_active_slot": "Slot dang hoat dong: {active} (adb sideload / recovery se flash vao slot du phong: {inactive})",
        "device_warn_unknown": "Thiet bi '{device}' khong giong XZ2 Compact (apollo/xz2c/SO-05K/SOV37/702SO/H8314/H8324).",
        "confirm_continue_unknown": "Ban co chac muon tiep tuc? (yes/no): ",

        # GPT
        "gpt_bad_sig": "Khong tim thay chu ky EFI PART; file GPT khong hop le.",
        "gpt_incomplete_arr": "Mang phan vung khong day du: can {need} B, thuc te {got} B.",
        "gpt_crc_status": "GPT CRC: header={hcrc} / array={acrc}",
        "gpt_crc_failed": "Kiem tra CRC GPT that bai; file dump co the bi hong. Da dung.",
        "gpt_missing_parts": "Thieu {sys_name} hoac userdata; khong phai GPT cua XZ2C.",
        "gpt_bad_order": "{sys_name} nam sau userdata; bo cuc phan vung khong duoc ho tro.",
        "gpt_same_size": "Kich thuoc muc tieu {target} MiB trung voi hien tai {current} MiB; khong can sua.",
        "gpt_no_shrink": (
            "Tu choi thu nho phan vung: diem dau moi cua userdata se ghi de len cac phan vung phia truoc. "
            "Hay dung tinh nang Rollback GPT de khoi phuc bang phan vung goc."
        ),
        "gpt_no_moved": "Khong tim thay phan vung nao giua {sys_name} va userdata; khong ho tro.",
        "gpt_disk_mismatch": "LBA du phong cua GPT ({backup_lba}) khong khop voi tong sector cua thiet bi ({disk_sectors}).",
        "gpt_overlap": "Chong lan giua {a} va {b}",
        "gpt_oob": "Vuot gioi han o dia: {name}",
        "gpt_neg": "Kich thuoc am: {name}",
        "gpt_userdata_small": "userdata con lai qua nho: {mib} MiB (toi thieu 1024 MiB).",
        "gpt_validation_fail": "Kiem tra bo cuc that bai: {errs}",
        "gpt_self_check_fail": "GPT moi tao khong vuot qua kiem tra CRC noi bo.",
        "gpt_resize_summary": "{sys_name}: {cur} -> {target} MiB ({delta_sign}{delta_mib} MiB), dich chuyen {moved_count} phan vung, userdata -> {ud_new} MiB",
        "gpt_disjoint_yes": "Vung dich chuyen tach biet hoan toan (du lieu cu van an toan neu rollback GPT).",
        "gpt_disjoint_no": "Co chong lan do delta nho; da tao lenh copy nguoc tung doan. Giu ky ban sao luu!",

        # Backup & Rollback
        "backup_start": "Dang sao luu toan bo vao: {out_dir}",
        "backup_sda_geom": "O dia /dev/block/sda: {bytes} bytes ({sectors} sectors, 4096 B/sector)",
        "backup_sda_invalid": "Kich thuoc sda khong hop le {bytes}: khong chia het cho 4096.",
        "backup_gpt_done": "Da sao luu gpt_head.bin va gpt_tail.bin ({size} B moi file).",
        "backup_gpt_size_err": "Sai kich thuoc file GPT: {name} co {got} B (can {exp} B).",
        "backup_part_ok": "  Da sao luu {name:<15} ({size} B, md5={md5})",
        "backup_part_skip": "  Bo qua     {name:<15} (khong ton tai hoac rong)",
        "backup_efs_ok": "Kiem tra EFS dat (modemst1/modemst2/fsg co du lieu va khac nhau).",
        "backup_efs_zero": "NGUY HIEM: Phan vung EFS ({parts}) bi TRANG TOAN SO 0! Modem dang loi. Hay khoi phuc EFS hoac dung lai!",
        "backup_manifest_saved": "Sao luu hoan tat. Da luu manifest: {manifest}",
        "rollback_prompt_dir": "Nhap duong dan thu muc sao luu: ",
        "rollback_what": "Chon muc khoi phuc: [1] Chi GPT  [2] Chi EFS  [3] Ca GPT + EFS  [0] Huy: ",
        "rollback_gpt_start": "Dang khoi phuc GPT head & tail tu {dir}...",
        "rollback_gpt_done": "Da khoi phuc GPT va doc lai bang phan vung.",
        "rollback_confirm": "Go '{token}' de xac nhan ghi vao thiet bi: ",
        "confirm_token": "CO",

        # Live & Offline Resize
        "prompt_gpt_file": "Duong dan file gpt_head.bin: ",
        "prompt_out_dir": "Thu muc xuat [{default}]: ",
        "prompt_slot": "Chon slot [a = system_a (mac dinh), b = system_b]: ",
        "prompt_target_slot": "Chon slot muc tieu [both = system_a + system_b (mac dinh), tiny-b = B 64 MiB, a, b]: ",
        "prompt_size": "Kich thuoc {sys_name} muc tieu (MiB) [6144 = khuyen dung (mac dinh), 8192 = GSI nang, {min_mib}..{max_mib}]: ",
        "preset_header": "Chon bo cuc phan vung:",
        "preset_1": "  1. Khuyen dung  - 6 GiB cho ca 2 slot (~46 GiB trong) [Mac dinh, OTA & sideload OK]",
        "preset_2": "  2. GSI nang     - 8 GiB cho ca 2 slot (~42 GiB trong) [Cho GSI port tu ROM hang]",
        "preset_3": "  3. Toi da bo nho - 8 GiB slot A + thu nho slot B 64 MiB (~49 GiB trong) [Nang cao]",
        "preset_4": "  4. Tuy chinh    - Tu chon slot (both / a / b / tiny-b) va dung luong MiB",
        "preset_prompt": "Nhap lua chon [1]: ",
        "tiny_b_warn": (
            "CANH BAO (Toi da bo nho / tiny-b): system_b se bi thu nho con 64 MiB.\n"
            "  - Cap nhat OTA trong Android se KHONG hoat dong.\n"
            "  - Moi lan muon dung 'adb sideload' de flash vao system_a, ban BAT BUOC phai chay\n"
            "    'fastboot set_active b' truoc, vao recovery o slot B roi moi sideload."
        ),
        "live_next_fastboot_tiny_b": (
            "  system_a da duoc mo rong va system_b hien la 64 MiB.\n"
            "  QUAN TRONG: Truoc khi dung 'adb sideload' de flash system_a, hay chay: fastboot set_active b\n"
            "  Neu flash truc tiep qua fastboot:\n"
            "  fastboot flash vbmeta_a vbmeta.img --disable-verity --disable-verification\n"
            "  fastboot flash boot_a boot.img"
        ),
        "invalid_slot": "Slot khong hop le. Hay nhap 'a' hoac 'b'.",
        "invalid_target_slot": "Slot khong hop le. Hay nhap 'both', 'tiny-b', 'a', hoac 'b'.",
        "invalid_size": "Kich thuoc phai la so nguyen tu {min_mib} den {max_mib}.",
        "live_warn_active_only": (
            "Ban chi chon slot dang hoat dong ({active}). Trong Lineage Recovery / TWRP, 'adb sideload' luon flash vao "
            "slot DU PHONG ({inactive}), nen flash ROM lon qua sideload van se loi! Khuyen dung: 'both' hoac '{inactive}'."
        ),
        "live_warn_efs": "EFS dang bi trang toan so 0. Khong nen chia lai phan vung truoc khi xu ly EFS.",
        "live_confirm_continue": "Van tiep tuc? Go '{token}' de xac nhan: ",
        "live_summary_title": "--- Ke hoach Chuyen doi ---",
        "live_step_backup": "[1/6] Dang tao ban sao luu bat buoc truoc khi sua GPT...",
        "live_step_gpt": "[2/6] Dang tinh toan bang GPT moi va script di chuyen du lieu...",
        "live_step_flash_gpt": "[3/6] Dang unmount va ghi bang GPT moi...",
        "live_step_relocate": "[4/6] Dang chay relocate.sh (di chuyen du lieu cac phan vung bi dich)...",
        "live_step_verify": "[5/6] Dang kiem tra MD5 cac phan vung quan trong voi ban sao luu...",
        "live_step_userdata": "[6/6] Dang format userdata sang ext4...",
        "live_busy_hint": "Thiet bi dang ban (busy) khi doc lai GPT. Hay khoi dong lai vao recovery va chay relocate.sh truoc khi vao Android!",
        "live_relocate_fail": "relocate.sh KHONG bao FAIL=0 va RELOCATE_DONE! KHONG khoi dong vao Android.",
        "live_md5_ok": "  MD5 khop {name:<12}: {md5}",
        "live_md5_mismatch": "  SAI MD5 tai {name}: ky vong {exp}, thuc te {got}!",
        "live_md5_abort": "Phat hien sai lech MD5 phan vung quan trong! Dang de nghi rollback GPT ngay lap tuc...",
        "live_offer_rollback": "Khoi phuc lai GPT cu ngay bay gio? (yes/no): ",
        "live_complete": "Chuyen doi hoan tat! Cac buoc tiep theo trong fastboot:",
        "live_next_fastboot": (
            "  fastboot flash vbmeta_{slot} vbmeta.img --disable-verity --disable-verification\n"
            "  fastboot flash boot_{slot} boot.img\n"
            "  (Sau do flash ROM quoc te / GSI va khoi dong lai)"
        ),
        "live_next_fastboot_both": (
            "  Ca system_a va system_b da duoc mo rong; 'adb sideload' trong recovery gio hoat dong tren ca 2 slot.\n"
            "  Neu flash qua fastboot:\n"
            "  fastboot flash vbmeta_a vbmeta.img --disable-verity --disable-verification\n"
            "  fastboot flash vbmeta_b vbmeta.img --disable-verity --disable-verification\n"
            "  fastboot flash boot_{active} boot.img"
        ),
        "offline_saved": "Da tao cac file trong {out_dir}:\n  - gpt_main_new.bin\n  - gpt_backup_new.bin\n  - relocate.sh\n  - flash_commands.txt",

        # Modem & EFS
        "modem_menu_title": "Kiem tra & Sua loi Modem / EFS",
        "modem_1": "1. Chan doan Modem, EFS, log pstore panic va cau hinh OEM",
        "modem_2": "2. Khoi phuc EFS (modemst1 + modemst2 + fsg) tu Ban sao luu",
        "modem_3": "3. Xay dung lai EFS (Xoa khoa NV nha mang Nhat -> bat autoselect)",
        "modem_4": "4. Va OEM cust.prop de bat IMS / VoLTE",
        "modem_0": "0. Quay lai",
        "modem_diag_efs": "Trang thai phan vung EFS:",
        "modem_diag_pstore": "Kiem tra pstore console-ramoops-0:",
        "modem_pstore_none": "  Khong co console-ramoops-0 (hoac khong co kernel panic gan day).",
        "modem_pstore_panic": "  Phat hien dau hieu panic: {indicators}",
        "modem_pstore_clean": "  Khong thay tu khoa panic modem/AVB trong console-ramoops-0.",
        "modem_diag_oem": "Cau hinh OEM ({slot}):",
        "modem_efs_restore_start": "Dang khoi phuc EFS (modemst1, modemst2, fsg) tu {dir}...",
        "modem_efs_restore_missing": "Thieu hoac loi file sao luu EFS: {files}. Tu choi khoi phuc thieu.",
        "modem_efs_node_missing": (
            "Chua thay node phan vung '{name}' trong recovery (thuong xay ra ngay sau khi khoi phuc GPT). "
            "Hay khoi dong lai vao recovery roi chay khoi phuc chi EFS (Muc 6 -> 2)."
        ),
        "modem_efs_restore_zero": "File sao luu {name} toan so 0! Tu choi ghi EFS loi.",
        "modem_efs_restore_done": "Da khoi phuc va kiem tra MD5 tat ca phan vung EFS.",
        "modem_rebuild_warn": (
            "Xay dung lai EFS se xoa dong thoi modemst1, modemst2 va fsg de modem tu tao lai NV "
            "va chay autoselect nha mang (IMEI trong TA duoc giu nguyen). "
            "Cong cu se sao luu truoc khi thuc hien."
        ),
        "modem_rebuild_done": "Da xoa dong bo EFS. Khoi dong lai Android de modem tu tao lai EFS.",
        "modem_oem_patched": "Da cap nhat OEM cust.prop tren oem_{slot} (them {added} thuoc tinh).",
        "modem_conf_updated": "Da cap nhat OEM modem.conf ({bytes} bytes, khong dem).",
    },
}


class Translator:
    """Lightweight translator holding active language state."""

    def __init__(self, lang: str = "en") -> None:
        self.set_lang(lang)

    def set_lang(self, lang: str) -> None:
        if lang not in SUPPORTED_LANGS:
            raise ValueError(f"Unsupported language: {lang}")
        self.lang = lang

    def t(self, key: str, **kwargs: object) -> str:
        table = STRINGS[self.lang]
        template = table.get(key) or STRINGS["en"].get(key, key)
        if kwargs:
            return template.format(**kwargs)
        return template
