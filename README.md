# xz2c-converter

[English](#english) | [Tiếng Việt](#tiếng-việt)

---

<a id="english"></a>
## English

Cross-platform (Windows & macOS) tool to prepare an unlocked Japanese **Sony Xperia XZ2 Compact** (`SO-05K` / `SOV37` / `702SO` / `apollo`) for global custom ROMs and GSIs.

### What You Need

1. **Unlocked bootloader** (`fastboot getvar unlocked` returns `yes`).
2. **Custom recovery** (**TWRP** or **Lineage Recovery**).
   - **Lineage Recovery users:** After booting recovery, enable ADB manually: **Advanced => Enable ADB**.
3. **Python 3.8+** and **Android `platform-tools` (`adb`)** on `PATH` (or place `platform-tools/` inside this folder).

### Before You Start (Important)

- **All data on internal storage (`userdata`) will be wiped.** Back up photos and files first.
- **Keep the backup folder safe** (copy `backups/xz2c_backup_.../` to another drive). It is your only way back if anything goes wrong.
- **Never skip `relocate.sh`** if running offline/manually — skipping it causes a boot loop. (Option 1 handles this automatically.)

### Quick Start (3 Steps)

1. **Boot Recovery & Connect USB:** Boot into TWRP or Lineage Recovery (**Advanced => Enable ADB**), then plug in USB.
2. **Run the Tool:**
   - **Windows:** Double-click `run.bat`
   - **macOS / Linux:** Run `./run.sh` (or `python3 main.py`)
3. **Choose `1. Auto Convert` and pick a layout:**

   | Preset | System size | Free `userdata` | Best for |
   |---|---|---|---|
   | **1. Recommended (Default)** | `6144 MiB` (6 GiB) on **both** A & B | ~46 GiB | LineageOS 22 + full GApps, Android 16 ROMs, most GSIs (`adb sideload` & OTA work normally) |
   | **2. Heavy GSI** | `8192 MiB` (8 GiB) on **both** A & B | ~42 GiB | Large OEM-port GSIs (HyperOS / OneUI / etc.) |
   | **3. Max Storage (Advanced)** | `8192 MiB` on A + **`64 MiB` tiny B** | ~49 GiB | Large ROMs/GSIs with maximum storage, **but see warnings below** |

   Type `YES` to confirm. The tool automatically backs up your GPT & EFS, resizes partitions, moves shifted data, verifies checksums, and formats `userdata`.

   > **⚠️ Warning for Preset 3 (Max Storage / `tiny-b`):**
   > - **In-OS OTA updates will NOT work.**
   > - **Every time you want to `adb sideload` a ROM into `system_a`**, you must first run `fastboot set_active b`, boot recovery on slot B, and then sideload (which flashes inactive `system_a`).
   > - Because `system_b` is shrunk, rolling back requires restoring your GPT backup.

   > **Already expanded `system_a` earlier?** If `system_a` is already `9648` or `16384` MiB, `both` will refuse to shrink it. Either choose **Custom → `b`** (`6144 MiB`), or use **6. Restore Backup** to roll back GPT to stock first.

4. **Flash Your ROM:** Reboot to fastboot (`adb reboot bootloader`) and flash `vbmeta` with verity/verification disabled before booting:
   ```bash
   fastboot flash vbmeta_a vbmeta.img --disable-verity --disable-verification
   fastboot flash vbmeta_b vbmeta.img --disable-verity --disable-verification
   fastboot flash boot_a boot.img
   ```
   Then flash or `adb sideload` your custom ROM / GSI as usual.

### Other Menu Options

- **2. Check Phone & Partition Sizes:** Read-only check of device model, active slot, and current partition sizes.
- **3. Backup Only:** Saves `gpt_head.bin`, `gpt_tail.bin`, and critical partitions (`TA`, `persist`, `modemst1/2`, `fsg`, `fsc`, `boot`, `modem`, `oem`, etc.) with checksums and an all-zero EFS check.
- **4. Offline GPT Generator:** Generates `gpt_main_new.bin`, `gpt_backup_new.bin`, `relocate.sh`, and `flash_commands.txt` from a local `gpt_head.bin` without connecting the phone.
- **5. Fix Modem / EFS / VoLTE:**
  - **Diagnose:** Checks EFS health, `pstore` kernel panic logs, and `oem` config.
  - **Restore EFS:** Atomically restores `modemst1`, `modemst2`, `fsg` (and `fsc`) from backup.
  - **Rebuild EFS:** Backs up first, then clears `modemst1`/`modemst2`/`fsg` so the modem resets carrier NV lock and enables `autoselect` for global SIMs (IMEI in `TA` is preserved).
  - **Patch OEM `cust.prop`:** Adds IMS/VoLTE override properties to `oem_a` or `oem_b`.
- **6. Restore Backup (Rollback):** Restores `gpt_head.bin`/`gpt_tail.bin` and/or EFS from a backup folder.

### CLI Reference

```bash
python3 main.py --lang en inspect
python3 main.py --lang en backup [--out-dir DIR]
python3 main.py --lang en resize-live --slot both --system-mib 6144
python3 main.py --lang en resize-live --slot tiny-b --system-mib 8192
python3 main.py --lang en resize-offline --main gpt_head.bin --slot both --system-mib 6144 --out-dir gpt_out
python3 main.py --lang en rollback --backup-dir backups/xz2c_backup_YYYYMMDD_HHMMSS --target gpt
python3 main.py --lang en modem diagnose [--slot a]
python3 main.py --lang en modem rebuild-efs
python3 main.py --lang en modem patch-oem --slot a
```

---

<a id="tiếng-việt"></a>
## Tiếng Việt

Công cụ đa nền tảng (Windows & macOS) giúp chuẩn bị **Sony Xperia XZ2 Compact** bản Nhật (`SO-05K` / `SOV37` / `702SO` / `apollo`) đã mở khóa bootloader để cài các bản ROM quốc tế và GSI.

### Bạn Cần Chuẩn Bị

1. **Đã mở khóa Bootloader** (`fastboot getvar unlocked` trả về `yes`).
2. **Đã cài Recovery** (**TWRP** hoặc **Lineage Recovery**).
   - **Người dùng Lineage Recovery:** Sau khi vào recovery, phải tự bật ADB: **Advanced => Enable ADB**.
3. Đã cài **Python 3.8+** và **Android `platform-tools` (`adb`)** trong `PATH` (hoặc chép thư mục `platform-tools/` vào cùng thư mục với công cụ).

### Lưu Ý Quan Trọng

- **Toàn bộ dữ liệu bộ nhớ trong (`userdata`) sẽ bị xóa.** Hãy sao lưu ảnh và dữ liệu cá nhân trước.
- **Giữ kỹ thư mục sao lưu** (chép `backups/xz2c_backup_.../` sang ổ đĩa khác). Đây là đường lui duy nhất nếu có sự cố.
- **Không bao giờ bỏ qua `relocate.sh`** nếu làm thủ công — bỏ qua sẽ gây treo logo/khởi động lại liên tục. (Chế độ **1. Chuyển đổi Tự động** đã làm sẵn bước này.)

### Bắt Đầu Nhanh (3 Bước)

1. **Vào Recovery & Cắm Cáp:** Khởi động vào TWRP hoặc Lineage Recovery (**Advanced => Enable ADB**), sau đó cắm cáp USB.
2. **Chạy Công Cụ:**
   - **Windows:** Nhấp đúp `run.bat`
   - **macOS / Linux:** Chạy `./run.sh` (hoặc `python3 main.py`)
3. **Chọn `1. Chuyển đổi Tự động` và chọn cấu hình:**

   | Cấu hình | Dung lượng `system` | `userdata` còn trống | Phù hợp cho |
   |---|---|---|---|
   | **1. Khuyên dùng (Mặc định)** | `6144 MiB` (6 GiB) cho **cả A & B** | ~46 GiB | LineageOS 22 + full GApps, ROM Android 16, hầu hết GSI (`adb sideload` & OTA bình thường) |
   | **2. GSI nặng** | `8192 MiB` (8 GiB) cho **cả A & B** | ~42 GiB | Các GSI port từ ROM hãng nặng (HyperOS / OneUI / v.v.) |
   | **3. Tối đa bộ nhớ (Nâng cao)** | `8192 MiB` cho A + **thu nhỏ B còn `64 MiB`** | ~49 GiB | ROM/GSI lớn + tối đa bộ nhớ, **nhưng xem cảnh báo bên dưới** |

   Gõ `CO` để xác nhận. Công cụ sẽ tự động sao lưu GPT & EFS, chia lại phân vùng, di chuyển dữ liệu, kiểm tra MD5 và format `userdata`.

   > **⚠️ Cảnh báo cho Cấu hình 3 (Tối đa bộ nhớ / `tiny-b`):**
   > - **Cập nhật OTA trong Android sẽ KHÔNG hoạt động.**
   > - **Mỗi lần muốn dùng `adb sideload` để flash ROM vào `system_a`**, bạn bắt buộc phải chạy `fastboot set_active b` trước, vào recovery ở slot B rồi mới sideload (khi đó sideload sẽ flash vào `system_a`).
   > - Vì `system_b` bị thu nhỏ, nếu muốn quay lại như cũ phải dùng bản sao lưu GPT để khôi phục.

   > **Nếu trước đó bạn đã mở rộng `system_a` rồi?** Nếu `system_a` đã là `9648` hoặc `16384` MiB, chế độ `both` sẽ từ chối thu nhỏ lại. Hãy chọn **Tùy chỉnh → `b`** (`6144 MiB`), hoặc dùng mục **6. Khôi phục Bản sao lưu** để đưa GPT về gốc trước.

4. **Flash ROM:** Khởi động lại vào fastboot (`adb reboot bootloader`) và flash `vbmeta` kèm cờ tắt verity/verification trước khi boot:
   ```bash
   fastboot flash vbmeta_a vbmeta.img --disable-verity --disable-verification
   fastboot flash vbmeta_b vbmeta.img --disable-verity --disable-verification
   fastboot flash boot_a boot.img
   ```
   Sau đó flash hoặc `adb sideload` ROM quốc tế / GSI như bình thường.

### Các Tính Năng Khác Trong Menu

- **2. Kiểm tra Điện thoại & Phân vùng:** Chỉ đọc, kiểm tra tên máy, slot đang chạy và kích thước các phân vùng.
- **3. Chỉ Sao lưu:** Sao lưu `gpt_head.bin`, `gpt_tail.bin` và các phân vùng quan trọng (`TA`, `persist`, `modemst1/2`, `fsg`, `fsc`, `boot`, `modem`, `oem`, v.v.) kèm checksum và kiểm tra lỗi EFS trắng toàn số 0.
- **4. Tạo GPT Offline:** Tạo sẵn `gpt_main_new.bin`, `gpt_backup_new.bin`, `relocate.sh` và `flash_commands.txt` từ file `gpt_head.bin` mà không cần cắm máy.
- **5. Sửa lỗi Modem / EFS / VoLTE:**
  - **Chẩn đoán:** Kiểm tra EFS, log `pstore` kernel panic và cấu hình `oem`.
  - **Khôi phục EFS:** Ghi lại đồng bộ `modemst1`, `modemst2`, `fsg` (và `fsc`) từ bản sao lưu.
  - **Xây dựng lại EFS:** Sao lưu trước, rồi xóa `modemst1`/`modemst2`/`fsg` để modem xóa khóa NV nhà mạng Nhật và chạy `autoselect` cho SIM quốc tế (IMEI trong `TA` vẫn được giữ nguyên).
  - **Vá OEM `cust.prop`:** Thêm các dòng bật IMS/VoLTE vào `oem_a` hoặc `oem_b`.
- **6. Khôi phục Bản sao lưu (Rollback):** Ghi lại `gpt_head.bin`/`gpt_tail.bin` và/hoặc EFS từ thư mục sao lưu.

### Tham Khảo Lệnh CLI

```bash
python3 main.py --lang vi inspect
python3 main.py --lang vi backup [--out-dir DIR]
python3 main.py --lang vi resize-live --slot both --system-mib 6144
python3 main.py --lang vi resize-live --slot tiny-b --system-mib 8192
python3 main.py --lang vi resize-offline --main gpt_head.bin --slot both --system-mib 6144 --out-dir gpt_out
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
