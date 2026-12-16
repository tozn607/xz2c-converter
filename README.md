# xz2c-converter

[English](#english) | [Tiếng Việt](#tiếng-việt)

---

<a id="english"></a>
## English

Cross-platform (Windows & macOS) tool to prepare an unlocked Japanese **Sony Xperia XZ2 Compact** (`SO-05K` / `SOV37` / `702SO` / `apollo`) for global custom ROMs and GSIs.

Japanese XZ2 Compact units ship with a `3648 MiB` `system` partition (too small for modern GSIs and custom ROMs like LineageOS 22+) and carrier-locked modem/NV defaults. `xz2c-converter` automates backing up critical partitions, resizing `system_a` or `system_b`, safely relocating shifted partitions, formatting `userdata`, and repairing modem/EFS/IMS settings.

### 1. Prerequisites

- **Bootloader unlocked** (`fastboot getvar unlocked` returns `yes`).
- **Custom recovery booted** (**TWRP** or **Lineage Recovery**) with USB debugging / ADB active.
  - **Lineage Recovery users:** You must manually enable ADB after booting into recovery: **Advanced => Enable ADB**.
- **Python 3.8+** installed on Windows or macOS.
- **Android `platform-tools` (`adb`)** installed and on `PATH` (or set `XZ2C_ADB=/path/to/adb`, or place the `platform-tools/` folder inside this repository).
- Reliable USB cable (USB 2.0 port recommended).

### 2. Safety Rules (Read Before Starting)

1. **Always back up GPT + EFS (`modemst1`, `modemst2`, `fsg`, `fsc`) to another disk** before modifying partitions. If anything goes wrong, these backups are your only way back.
2. **Never skip `relocate.sh`** after flashing a resized GPT. Resizing only moves partition boundaries; `relocate.sh` copies the actual data of the ~20–30 shifted partitions to their new LBAs. Skipping it causes an ~8-second boot loop.
3. **`userdata` is wiped by design.** Back up all photos and personal files before starting.
4. **Never shrink `system` directly.** Shrinking moves `userdata`'s start backward over preceding partitions. To revert to stock or a smaller layout, use **Rollback GPT** from your backup.

### 3. Quick Start

- **Windows:** Double-click `run.bat` (or open Command Prompt and run `py -3 main.py`).
- **macOS / Linux:** Run `./run.sh` (or `python3 main.py`).

On startup without subcommands, the tool prompts you to choose **English** or **Tiếng Việt** and opens the interactive menu.

### 4. Step-by-Step Guided Conversion (Live Mode)

1. Boot your phone into **TWRP** or **Lineage Recovery** and connect it via USB. If using **Lineage Recovery**, go to **Advanced => Enable ADB** first so `adb` can see the device.
2. Launch `xz2c-converter` and select **1. Live Guided Conversion**.
3. Choose the target slot:
   - `both` (`system_a` + `system_b`, **recommended default**) — Android A/B recoveries (`adb sideload` in Lineage Recovery / TWRP) always flash to the **inactive** slot (for example, `system_b` when slot `a` is active). Resizing **both** slots ensures sideloading, OTA updates, and `fastboot` all work regardless of which slot is active.
   - `a` (`system_a` only) or `b` (`system_b` only) — only resize a single slot if you specifically intend to flash that slot via `fastboot` or keep the other slot untouched.
4. Choose the target `system` size (for `both` mode on the 64 GB model, where stock `system_a = 3648 MiB`, `system_b = 3648 MiB`, `userdata` ≈ 50.9 GiB):

   | Target per slot | Total taken from `userdata` | Remaining `userdata` | Best for |
   |---|---|---|---|
   | **`5120` MiB (5 GiB)** | ~2.9 GiB | **~48 GiB** | LineageOS 22 / AOSP 15–16 + MindTheGapps/core GApps (minimal waste) |
   | **`6144` MiB (6 GiB)** *(sweet spot, default)* | ~4.9 GiB | **~46 GiB** | LineageOS 22 + full GApps, Android 16 ROMs, and most GSIs with headroom |
   | **`8192` MiB (8 GiB)** | ~8.9 GiB | **~42 GiB** | Heavy OEM-port GSIs (HyperOS / OneUI / etc.) |

   > **Note:** You don't need `9648` or `16384` on both slots unless you specifically flash massive GSIs (valid custom range: `3648`–`16384` MiB). If you already expanded `system_a` to `9648` or `16384` earlier, `both` will refuse to shrink `system_a` — either run `slot = b` with `6144` (or `5120`), or **Rollback GPT** to stock first and then run `both` with `6144`.
5. Review the layout summary and type `YES` to confirm. The tool automatically runs:
   1. **Full Backup & EFS Check:** Dumps `gpt_head.bin`, `gpt_tail.bin`, and critical partitions (`TA`, `persist`, `xflkeystore`, `modemst1`, `modemst2`, `fsg`, `fsc`, `boot`, `vbmeta`, `dtbo`, `modem`, `oem`, etc.) to `backups/xz2c_backup_<timestamp>/` with MD5/SHA256 `manifest.json`. Aborts if EFS is all-zero unless explicitly overridden.
   2. **GPT Generation:** Computes the new primary/backup GPTs, verifies both CRC32s, and generates an overlap-safe `relocate.sh` (sorted descending by old LBA, using reverse-chunked `dd` if any partition is larger than `delta`).
   3. **Flash GPT:** Unmounts `sda` partitions, flashes `gpt_main_new.bin` and `gpt_backup_new.bin`, and runs `sync; blockdev --rereadpt /dev/block/sda`.
   4. **Relocate Data:** Pushes and executes `/tmp/relocate.sh` and verifies `FAIL=0` and `RELOCATE_DONE`.
   5. **MD5 Verification:** Compares live MD5s of shifted critical partitions (`modemst1`, `modemst2`, `fsg`, `fsc`, `keystore`, `frp`, `misc`) against the pre-resize backup. If any mismatch is detected, it offers immediate GPT rollback.
   6. **Format `userdata`:** Formats `userdata` as `ext4` (`mke2fs -t ext4 -F -F`, never `make_f2fs`).
6. Reboot to **fastboot** (`adb reboot bootloader`) and flash `vbmeta` with verity/verification disabled before booting or flashing your global ROM/GSI:
   ```bash
   fastboot flash vbmeta_a vbmeta.img --disable-verity --disable-verification
   fastboot flash boot_a boot.img
   ```
   *(Replace `_a` with `_b` if you resized `system_b`.)*

### 5. Offline Mode

If you already dumped `gpt_head.bin` manually and only want to generate the files without connecting the phone:
- Select **4. Offline GPT Resize** in the menu (or use `resize-offline`).
- Outputs `gpt_main_new.bin`, `gpt_backup_new.bin`, `relocate.sh`, and `flash_commands.txt` to your chosen output folder.

### 6. Modem & EFS Repair

Select **5. Modem & EFS Repair / Diagnostics** for:
1. **Diagnose Modem, EFS, pstore, and OEM config (read-only):** Checks `modemst1`/`modemst2`/`fsg`/`fsc` MD5s for all-zero corruption, scans `/sys/fs/pstore/console-ramoops-0` for modem/AVB kernel panics, and inspects `oem` `modem.conf` and `cust.prop`.
2. **Restore EFS from Backup:** Atomically restores `modemst1`, `modemst2`, and `fsg` (plus `fsc` if present) with read-back MD5 verification. Refuses partial or all-zero backups.
3. **Rebuild EFS (Clear Carrier NV Lock):** Takes a fresh backup first, then atomically zeroes `modemst1`, `modemst2`, and `fsg`. On next boot, the modem rebuilds EFS from scratch and runs carrier `autoselect` for global SIMs while preserving your IMEI (stored in `TA`).
4. **Patch OEM `cust.prop`:** Mounts `oem_a` or `oem_b` and idempotently appends the four `persist.dbg.*` IMS/VoLTE override properties.

### 7. Rollback / Recovery

Select **6. Rollback GPT / EFS from Backup** (or use `rollback`) and provide your `backups/xz2c_backup_<timestamp>/` folder to restore `gpt_head.bin` + `gpt_tail.bin` and/or EFS partitions.

### 8. CLI Subcommands Reference

```bash
python3 main.py --lang en inspect
python3 main.py --lang en backup [--out-dir DIR]
python3 main.py --lang en resize-live --slot both --system-mib 6144
python3 main.py --lang en resize-offline --main gpt_head.bin --slot both --system-mib 6144 --out-dir gpt_out
python3 main.py --lang en rollback --backup-dir backups/xz2c_backup_YYYYMMDD_HHMMSS --target gpt
python3 main.py --lang en modem diagnose [--slot a]
python3 main.py --lang en modem restore-efs --backup-dir backups/xz2c_backup_YYYYMMDD_HHMMSS
python3 main.py --lang en modem rebuild-efs
python3 main.py --lang en modem patch-oem --slot a
```

---

<a id="tiếng-việt"></a>
## Tiếng Việt

Công cụ Windows & macOS giúp chuẩn bị **Sony Xperia XZ2 Compact** bản Nhật (`SO-05K` / `SOV37` / `702SO` / `apollo`) đã mở khóa bootloader để cài các bản ROM quốc tế và GSI.

Các máy XZ2 Compact Nhật mặc định chỉ có phân vùng `system` `3648 MiB` (quá nhỏ cho GSI hiện đại và ROM như LineageOS 22+) và bị khóa cấu hình modem/NV theo nhà mạng Nhật. `xz2c-converter` tự động sao lưu các phân vùng quan trọng, mở rộng `system_a` hoặc `system_b`, di chuyển dữ liệu các phân vùng bị đẩy lùi một cách an toàn, format `userdata` và sửa lỗi modem/EFS/IMS.

### 1. Yêu cầu trước khi thực hiện

- **Đã mở khóa Bootloader** (`fastboot getvar unlocked` trả về `yes`).
- **Đã vào Recovery** (**TWRP** hoặc **Lineage Recovery**) và kết nối được `adb`.
  - **Người dùng Lineage Recovery:** Sau khi vào recovery, bạn phải tự bật ADB thủ công: **Advanced => Enable ADB**.
- Đã cài **Python 3.8+** trên Windows hoặc macOS.
- Đã cài **Android `platform-tools` (`adb`)** trong `PATH` (hoặc đặt biến môi trường `XZ2C_ADB=/duong/dan/adb`, hoặc chép thư mục `platform-tools/` vào thư mục repo này).
- Cáp USB tốt (khuyên dùng cổng USB 2.0).

### 2. Quy tắc an toàn (Đọc kỹ trước khi làm)

1. **Luôn sao lưu GPT + EFS (`modemst1`, `modemst2`, `fsg`, `fsc`) sang ổ đĩa khác** trước khi sửa phân vùng. Đây là đường lui duy nhất nếu xảy ra sự cố.
2. **Tuyệt đối không bỏ qua `relocate.sh`** sau khi ghi bảng GPT mới. Sửa GPT chỉ đổi ranh giới phân vùng; `relocate.sh` mới là bước chép dữ liệu của ~20–30 phân vùng phía sau sang vị trí LBA mới. Bỏ qua bước này máy sẽ bị treo logo / khởi động lại mỗi ~8 giây.
3. **`userdata` sẽ bị xóa sạch.** Hãy sao lưu ảnh và dữ liệu cá nhân trước khi bắt đầu.
4. **Không thu nhỏ `system` trực tiếp.** Thu nhỏ sẽ làm điểm đầu `userdata` ghi đè ngược lên các phân vùng phía trước. Để quay về kích thước cũ, hãy dùng tính năng **Rollback GPT** từ bản sao lưu.

### 3. Bắt đầu nhanh

- **Windows:** Nhấp đúp `run.bat` (hoặc mở Command Prompt và chạy `py -3 main.py`).
- **macOS / Linux:** Chạy `./run.sh` (hoặc `python3 main.py`).

Khi mở không kèm tham số, công cụ sẽ hỏi chọn ngôn ngữ (**English** hoặc **Tiếng Việt**) và hiện menu tương tác.

### 4. Hướng dẫn chuyển đổi trực tiếp từng bước (Live Mode)

1. Khởi động điện thoại vào **TWRP** hoặc **Lineage Recovery** và cắm cáp USB. Nếu dùng **Lineage Recovery**, hãy vào **Advanced => Enable ADB** trước để `adb` nhận diện được thiết bị.
2. Mở `xz2c-converter` và chọn **1. Chuyển đổi Trực tiếp**.
3. Chọn slot mục tiêu:
   - `both` (`system_a` + `system_b`, **khuyên dùng / mặc định**) — Recovery A/B (`adb sideload` trong Lineage Recovery / TWRP) luôn flash vào slot **dự phòng / không hoạt động** (ví dụ: đang ở slot `a` thì sideload sẽ ghi vào `system_b`). Mở rộng **cả hai** slot giúp `adb sideload`, OTA và `fastboot` đều hoạt động bình thường.
   - `a` (chỉ `system_a`) hoặc `b` (chỉ `system_b`) — chỉ chọn nếu bạn chủ đích flash trực tiếp vào slot đó qua `fastboot` hoặc muốn giữ nguyên slot còn lại.
4. Chọn dung lượng `system` mục tiêu (cho chế độ `both` trên bản 64 GB, mặc định `system_a = 3648 MiB`, `system_b = 3648 MiB`, `userdata` ≈ 50.9 GiB):

   | Dung lượng mỗi slot | Tổng trừ từ `userdata` | `userdata` còn lại | Phù hợp cho |
   |---|---|---|---|
   | **`5120` MiB (5 GiB)** | ~2.9 GiB | **~48 GiB** | LineageOS 22 / AOSP 15–16 + MindTheGapps/GApps gọn (tiết kiệm nhất) |
   | **`6144` MiB (6 GiB)** *(tối ưu, mặc định)* | ~4.9 GiB | **~46 GiB** | LineageOS 22 + full GApps, ROM Android 16 và hầu hết GSI |
   | **`8192` MiB (8 GiB)** | ~8.9 GiB | **~42 GiB** | Các GSI port từ ROM hãng nặng (HyperOS / OneUI / v.v.) |

   > **Lưu ý:** Bạn không cần đặt `9648` hay `16384` cho cả 2 slot trừ khi flash GSI cực lớn (dải tùy chỉnh hợp lệ: `3648`–`16384` MiB). Nếu trước đó bạn đã lỡ mở rộng `system_a` lên `9648` hoặc `16384`, chế độ `both` sẽ từ chối thu nhỏ `system_a` — hãy chọn `slot = b` với `6144` (hoặc `5120`), hoặc **Rollback GPT** về gốc rồi chạy `both` với `6144`.
5. Kiểm tra bảng tóm tắt và gõ `CO` để xác nhận. Công cụ sẽ tự động thực hiện lần lượt:
   1. **Sao lưu & Kiểm tra EFS:** Dump `gpt_head.bin`, `gpt_tail.bin` và các phân vùng quan trọng (`TA`, `persist`, `xflkeystore`, `modemst1`, `modemst2`, `fsg`, `fsc`, `boot`, `vbmeta`, `dtbo`, `modem`, `oem`, v.v.) vào `backups/xz2c_backup_<timestamp>/` kèm `manifest.json` (MD5/SHA256). Tự động dừng nếu phát hiện EFS bị trắng toàn số 0 (trừ khi bạn xác nhận ghi đè).
   2. **Tạo bảng GPT mới:** Tính toán GPT chính/dự phòng, tự kiểm tra CRC32 và tạo `relocate.sh` an toàn (sắp xếp theo LBA cũ giảm dần, tự chia nhỏ `dd` ngược nếu có phân vùng lớn hơn `delta`).
   3. **Ghi GPT mới:** Unmount các phân vùng `sda`, ghi `gpt_main_new.bin` và `gpt_backup_new.bin`, chạy `sync; blockdev --rereadpt /dev/block/sda`.
   4. **Di chuyển dữ liệu:** Đẩy và chạy `/tmp/relocate.sh`, kiểm tra kết quả phải có `FAIL=0` và `RELOCATE_DONE`.
   5. **Đối chiếu MD5:** So sánh MD5 trực tiếp trên máy của các phân vùng quan trọng bị dịch chuyển (`modemst1`, `modemst2`, `fsg`, `fsc`, `keystore`, `frp`, `misc`) với bản sao lưu. Nếu sai lệch, công cụ sẽ đề nghị Rollback GPT ngay lập tức.
   6. **Format `userdata`:** Format `userdata` sang `ext4` (`mke2fs -t ext4 -F -F`, tuyệt đối không dùng `make_f2fs`).
6. Khởi động lại vào **fastboot** (`adb reboot bootloader`) và flash `vbmeta` kèm cờ tắt verity/verification trước khi boot hoặc flash ROM quốc tế / GSI:
   ```bash
   fastboot flash vbmeta_a vbmeta.img --disable-verity --disable-verification
   fastboot flash boot_a boot.img
   ```
   *(Thay `_a` bằng `_b` nếu bạn mở rộng `system_b`.)*

### 5. Chế độ Offline

Nếu bạn đã dump sẵn `gpt_head.bin` và chỉ muốn tạo file mà không cần cắm điện thoại:
- Chọn **4. Tạo bảng GPT Offline** trong menu (hoặc dùng lệnh `resize-offline`).
- Công cụ xuất ra `gpt_main_new.bin`, `gpt_backup_new.bin`, `relocate.sh` và `flash_commands.txt` trong thư mục bạn chọn.

### 6. Kiểm tra & Sửa lỗi Modem / EFS

Chọn **5. Kiểm tra & Sửa lỗi Modem / EFS** để sử dụng:
1. **Chẩn đoán Modem, EFS, pstore và OEM (chỉ đọc):** Kiểm tra MD5 của `modemst1`/`modemst2`/`fsg`/`fsc` xem có bị trắng toàn số 0 không, đọc `/sys/fs/pstore/console-ramoops-0` tìm lỗi kernel panic liên quan modem/AVB, và xem `modem.conf` / `cust.prop` trên `oem`.
2. **Khôi phục EFS từ bản sao lưu:** Ghi đồng bộ `modemst1`, `modemst2`, `fsg` (và `fsc` nếu có) kèm kiểm tra lại MD5. Từ chối ghi nếu thiếu file hoặc file bị trắng toàn số 0.
3. **Xây dựng lại EFS (Xóa khóa NV nhà mạng Nhật):** Tự động sao lưu trước, sau đó xóa đồng bộ `modemst1`, `modemst2`, `fsg`. Khi khởi động lại, modem sẽ tự tạo lại EFS và chạy `autoselect` cho SIM quốc tế (IMEI trong `TA` vẫn được giữ nguyên).
4. **Vá OEM `cust.prop`:** Mount `oem_a` hoặc `oem_b` và thêm 4 thuộc tính `persist.dbg.*` để bật IMS/VoLTE.

### 7. Khôi phục / Rollback

Chọn **6. Khôi phục GPT / EFS từ Bản sao lưu** (hoặc dùng lệnh `rollback`) và nhập đường dẫn thư mục `backups/xz2c_backup_<timestamp>/` để ghi lại `gpt_head.bin` + `gpt_tail.bin` và/hoặc các phân vùng EFS.

### 8. Tham khảo lệnh CLI

```bash
python3 main.py --lang vi inspect
python3 main.py --lang vi backup [--out-dir DIR]
python3 main.py --lang vi resize-live --slot both --system-mib 6144
python3 main.py --lang vi resize-offline --main gpt_head.bin --slot both --system-mib 6144 --out-dir gpt_out
python3 main.py --lang vi rollback --backup-dir backups/xz2c_backup_YYYYMMDD_HHMMSS --target gpt
python3 main.py --lang vi modem diagnose [--slot a]
python3 main.py --lang vi modem restore-efs --backup-dir backups/xz2c_backup_YYYYMMDD_HHMMSS
python3 main.py --lang vi modem rebuild-efs
python3 main.py --lang vi modem patch-oem --slot a
```

---

## Credits & License

Core GPT layout arithmetic, CRC32 recomputation, partition backup list, EFS all-zero detection, EFS rebuild unlock, and OEM IMS/VoLTE fixes are based on the work of **zywro** ([Ray9426](https://github.com/Ray9426)):
- `xz2c-partition-resizer`
- `XZ2C-tutorial-tools_v1.0`

MIT License — see [LICENSE](LICENSE).
