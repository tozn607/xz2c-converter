# xz2c-converter

[English](#english) | [Tiếng Việt](#tiếng-việt)

---

<a id="english"></a>
## English

Cross-platform (Windows & macOS) tool to prepare an unlocked Japanese **Sony Xperia XZ2 Compact** (`SO-05K` / `SOV37` / `702SO` / `apollo`) for global custom ROMs and GSIs.

### What You Need

1. **Unlocked bootloader** (`fastboot getvar unlocked` = `yes`).
2. **TWRP** or **Lineage Recovery**.
   - **Lineage Recovery:** Enable ADB manually: **Advanced => Enable ADB**.
3. **Python 3.8+** and **Android `platform-tools` (`adb`)** on `PATH` (or in `platform-tools/` here).

### Before You Start

- **`userdata` will be wiped.** Back up your files first.
- **Copy `backups/xz2c_backup_.../` to another drive** — it's your only way back.

### Quick Start

1. Boot into **TWRP** or **Lineage Recovery** (**Advanced => Enable ADB**) and plug in USB.
2. Run `run.bat` (Windows) or `./run.sh` (macOS/Linux).
3. Choose **1. Auto Convert** and pick a layout:

   | Option | Layout | Free `userdata` | Notes |
   |---|---|---|---|
   | **1. Default** | `9648 MiB` on **both** A & B | ~40 GiB | OTA & `adb sideload` work normally |
   | **2. Tiny B** | `9648 MiB` on A + **`64 MiB` tiny B** | ~47 GiB | **No OTA / sideload from slot A.** Stay on slot A (do not switch to slot B); flash `system_a` via fastboot |
   | **3. Custom** | Pick slot (`both` / `tiny-b` / `a` / `b`) and MiB | Varies | Valid range: `3648`–`16384` MiB |

4. Type `YES` to confirm. The tool backs up GPT & EFS, resizes, moves data, checks MD5s, and formats `userdata`.
5. Reboot to fastboot (`adb reboot bootloader`) and flash `vbmeta`:
   ```bash
   fastboot flash vbmeta_a vbmeta.img --disable-verity --disable-verification
   fastboot flash vbmeta_b vbmeta.img --disable-verity --disable-verification
   fastboot flash boot_a boot.img
   ```
   Then flash or `adb sideload` your ROM/GSI.

### Menu

- **1. Auto Convert** — Full guided resize + backup + relocate + format.
- **2. Check Phone** — Read-only device, slot, and partition info.
- **3. Backup** — Dump GPT, EFS, and critical partitions.
- **4. Offline GPT** — Generate files from a local `gpt_head.bin`.
- **5. Modem / EFS** — Diagnose, restore EFS, rebuild EFS (reset carrier lock), patch VoLTE/IMS.
- **6. Restore Backup** — Roll back GPT and/or EFS.

### CLI

```bash
python3 main.py --lang en inspect
python3 main.py --lang en backup [--out-dir DIR]
python3 main.py --lang en resize-live --slot both --system-mib 9648
python3 main.py --lang en resize-live --slot tiny-b --system-mib 9648
python3 main.py --lang en resize-offline --main gpt_head.bin --slot both --system-mib 9648 --out-dir gpt_out
python3 main.py --lang en rollback --backup-dir backups/xz2c_backup_YYYYMMDD_HHMMSS --target gpt
python3 main.py --lang en modem diagnose [--slot a]
python3 main.py --lang en modem rebuild-efs
python3 main.py --lang en modem patch-oem --slot a
```

---

<a id="tiếng-việt"></a>
## Tiếng Việt

Công cụ (Windows & macOS) chuẩn bị **Sony Xperia XZ2 Compact** bản Nhật (`SO-05K` / `SOV37` / `702SO` / `apollo`) đã mở khóa bootloader để cài ROM quốc tế và GSI.

### Cần Chuẩn Bị

1. **Đã mở khóa Bootloader** (`fastboot getvar unlocked` = `yes`).
2. **TWRP** hoặc **Lineage Recovery**.
   - **Lineage Recovery:** Tự bật ADB: **Advanced => Enable ADB**.
3. **Python 3.8+** và **Android `platform-tools` (`adb`)** trong `PATH` (hoặc thư mục `platform-tools/` ở đây).

### Lưu Ý

- **`userdata` sẽ bị xóa sạch.** Hãy sao lưu dữ liệu trước.
- **Chép `backups/xz2c_backup_.../` sang ổ khác** — đường lui duy nhất nếu có lỗi.

### Bắt Đầu Nhanh

1. Vào **TWRP** hoặc **Lineage Recovery** (**Advanced => Enable ADB**) và cắm USB.
2. Chạy `run.bat` (Windows) hoặc `./run.sh` (macOS/Linux).
3. Chọn **1. Chuyển đổi Tự động** và chọn bố cục:

   | Tùy chọn | Bố cục | `userdata` trống | Ghi chú |
   |---|---|---|---|
   | **1. Mặc định** | `9648 MiB` cho **cả A & B** | ~40 GiB | OTA & `adb sideload` bình thường |
   | **2. B nhỏ** | `9648 MiB` cho A + **`64 MiB` B nhỏ** | ~47 GiB | **Mất OTA / sideload từ slot A.** Giữ nguyên slot A (không chuyển sang slot B); flash `system_a` qua fastboot |
   | **3. Tùy chỉnh** | Tự chọn slot (`both` / `tiny-b` / `a` / `b`) và MiB | Tùy chọn | Dải: `3648`–`16384` MiB |

4. Gõ `CO` để xác nhận. Công cụ tự sao lưu GPT & EFS, chia lại phân vùng, chuyển dữ liệu, kiểm tra MD5 và format `userdata`.
5. Vào fastboot (`adb reboot bootloader`) và flash `vbmeta`:
   ```bash
   fastboot flash vbmeta_a vbmeta.img --disable-verity --disable-verification
   fastboot flash vbmeta_b vbmeta.img --disable-verity --disable-verification
   fastboot flash boot_a boot.img
   ```
   Sau đó flash hoặc `adb sideload` ROM/GSI.

### Menu

- **1. Chuyển đổi Tự động** — Sao lưu + mở rộng + chuyển dữ liệu + format.
- **2. Kiểm tra Máy** — Xem thông tin máy, slot, dung lượng (chỉ đọc).
- **3. Sao lưu** — Lưu GPT, EFS và các phân vùng quan trọng.
- **4. Tạo GPT Offline** — Tạo file từ `gpt_head.bin` có sẵn.
- **5. Sửa Modem / EFS** — Chẩn đoán, khôi phục EFS, xây dựng lại EFS (xóa khóa nhà mạng), vá VoLTE/IMS.
- **6. Khôi phục Sao lưu** — Rollback GPT và/hoặc EFS.

### CLI

```bash
python3 main.py --lang vi inspect
python3 main.py --lang vi backup [--out-dir DIR]
python3 main.py --lang vi resize-live --slot both --system-mib 9648
python3 main.py --lang vi resize-live --slot tiny-b --system-mib 9648
python3 main.py --lang vi resize-offline --main gpt_head.bin --slot both --system-mib 9648 --out-dir gpt_out
python3 main.py --lang vi rollback --backup-dir backups/xz2c_backup_YYYYMMDD_HHMMSS --target gpt
python3 main.py --lang vi modem diagnose [--slot a]
python3 main.py --lang vi modem rebuild-efs
python3 main.py --lang vi modem patch-oem --slot a
```

---

## Credits & License

Core GPT layout arithmetic, CRC32 recomputation, partition backup list, EFS all-zero detection, EFS rebuild unlock, and OEM IMS/VoLTE fixes are based on the work of **zywro** ([Ray9426](https://github.com/Ray9426)):
- `xz2c-partition-resizer`
- `XZ2C-tutorial-tools_v1.0`

MIT License — see [LICENSE](LICENSE).
