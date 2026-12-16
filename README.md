# xz2c-converter

Cross-platform (Windows & macOS) bilingual (**English / Tiếng Việt**) tool to prepare an unlocked Japanese **Sony Xperia XZ2 Compact** (`SO-05K` / `SOV37` / `702SO` / `apollo`) for global custom ROMs and GSIs.

> **Prerequisites:** Bootloader is already unlocked and the phone can boot into **TWRP** or **Lineage Recovery** with `adb` available.

---

## Features / Tính năng

- **Bilingual UI (EN / VI):** Interactive menu and CLI (`--lang en` / `--lang vi`).
- **Pre-Operation Backup & EFS Health Check:** Dumps `gpt_head.bin`, `gpt_tail.bin`, and critical partitions (`TA`, `persist`, `modemst1`, `modemst2`, `fsg`, `fsc`, `boot`, `vbmeta`, `modem`, `oem`, etc.) with MD5/SHA256 `manifest.json`, and detects all-zero EFS corruption.
- **Safe GPT Resizing (`9648 MiB` standard / `16384 MiB` LineageOS 22+):** Enlarges `system_a` or `system_b`, shifts intermediate partitions, shrinks `userdata` head, recomputes header & array CRC32s, and generates an **overlap-safe `relocate.sh`** (descending order + reverse-chunked copy if `size > delta`).
- **Live Recovery Workflow:** Automates Backup → Resize → Flash GPT → `relocate.sh` → MD5 Verification (offers immediate GPT rollback on mismatch) → `mke2fs -t ext4` on `userdata`.
- **Modem & EFS Repair:** Diagnoses `modemst1/2/fsg` and `pstore` panic logs, atomically restores EFS from backup, rebuilds EFS to clear Japanese carrier NV lock (preserving IMEI in `TA`), and patches `oem` `cust.prop` for IMS/VoLTE.

## Safety Rules / Quy tắc an toàn

1. **Always back up GPT + EFS (`modemst1`, `modemst2`, `fsg`, `fsc`) to another disk** before modifying partitions.
2. **Never skip `relocate.sh`** after flashing a resized GPT, or the device will boot-loop.
3. **`userdata` is wiped** during resizing—back up personal files first.
4. **Never shrink `system` directly**—use **Rollback GPT** to restore the original table.

## Quick Start / Bắt đầu nhanh

Requires **Python 3.8+** and **Android `platform-tools` (`adb`)** on `PATH` (or set `XZ2C_ADB`, or place `platform-tools/` in the repo folder).

- **Windows:** Double-click `run.bat` (or run `py -3 main.py`).
- **macOS / Linux:** Run `./run.sh` (or `python3 main.py`).

### CLI Subcommands

```bash
python3 main.py --lang en inspect
python3 main.py --lang vi backup
python3 main.py --lang en resize-live --slot a --system-mib 16384
python3 main.py --lang en resize-offline --main gpt_head.bin --slot a --system-mib 9648 --out-dir gpt_out
python3 main.py --lang en rollback --backup-dir backups/xz2c_backup_YYYYMMDD_HHMMSS --target gpt
python3 main.py --lang en modem diagnose
python3 main.py --lang en modem rebuild-efs
python3 main.py --lang en modem patch-oem --slot a
```

## Credits

Core GPT layout arithmetic, CRC32 recomputation, partition backup list, EFS all-zero detection, EFS rebuild unlock, and OEM IMS/VoLTE fixes are based on the work of **zywro** ([Ray9426](https://github.com/Ray9426)):
- `xz2c-partition-resizer`
- `XZ2C-tutorial-tools_v1.0`

## License

MIT License — see [LICENSE](LICENSE).
