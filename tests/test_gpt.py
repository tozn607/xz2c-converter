"""Unit tests for GPT resizing, CRC32, and overlap-safe relocation."""

from __future__ import annotations

import os
import re
import struct
import sys
import unittest
import uuid
import zlib

from xz2c_converter.gpt import (
    ENTRY_SIZE,
    GPT_SIG,
    SECTOR_SIZE,
    SECTORS_PER_MIB,
    GptError,
    build_resized_tables,
    generate_relocate_script,
)

REF_RESIZER_DIR = "/Users/tozn/Execs/xz2c/xz2c-partition-resizer"


def _crc32(data: bytes) -> int:
    return zlib.crc32(data) & 0xFFFFFFFF


def make_synthetic_xz2c_gpt(total_sectors: int = 15_620_096) -> tuple[bytes, dict[str, tuple[int, int]]]:
    """Create a valid 4096-byte-sector GPT matching XZ2C 64GB layout."""
    first_usable = 6
    arr_sectors = 4
    last_usable = total_sectors - 1 - arr_sectors - 1
    backup_lba = total_sectors - 1

    # Partition definitions: (name, mib_size)
    specs = [
        ("xbl_a", 4),
        ("boot_a", 64),
        ("system_a", 3648),
        ("oem_a", 256),
        ("modem_a", 240),
        ("modemst1", 2),
        ("modemst2", 2),
        ("fsg", 2),
        ("fsc", 1),
        ("keystore", 1),
        ("frp", 1),
        ("misc", 1),
        ("fsmetadata", 16),
        ("system_b", 3648),
        ("vendor_b", 1024),
    ]

    arr = bytearray(128 * ENTRY_SIZE)
    cur = 1024  # realistic offset after early partitions
    part_ranges: dict[str, tuple[int, int]] = {}

    idx = 0
    for name, mib in specs:
        sectors = mib * SECTORS_PER_MIB
        start = cur
        end = cur + sectors - 1
        cur = end + 1
        part_ranges[name] = (start, end)
        type_guid = uuid.uuid4().bytes_le
        part_guid = uuid.uuid4().bytes_le
        name_u16 = name.encode("utf-16-le").ljust(72, b"\x00")[:72]
        struct.pack_into("<16s16sQQQ72s", arr, idx * ENTRY_SIZE, type_guid, part_guid, start, end, 0, name_u16)
        idx += 1

    # userdata up to rddata (last 16 MiB)
    rddata_sectors = 16 * SECTORS_PER_MIB
    ud_start = cur
    ud_end = last_usable - rddata_sectors
    part_ranges["userdata"] = (ud_start, ud_end)
    struct.pack_into(
        "<16s16sQQQ72s",
        arr,
        idx * ENTRY_SIZE,
        uuid.uuid4().bytes_le,
        uuid.uuid4().bytes_le,
        ud_start,
        ud_end,
        0,
        "userdata".encode("utf-16-le").ljust(72, b"\x00"),
    )
    idx += 1

    rd_start = ud_end + 1
    rd_end = last_usable
    part_ranges["rddata"] = (rd_start, rd_end)
    struct.pack_into(
        "<16s16sQQQ72s",
        arr,
        idx * ENTRY_SIZE,
        uuid.uuid4().bytes_le,
        uuid.uuid4().bytes_le,
        rd_start,
        rd_end,
        0,
        "rddata".encode("utf-16-le").ljust(72, b"\x00"),
    )

    arr_crc = _crc32(bytes(arr))
    dguid = uuid.uuid4().bytes_le
    hdr = bytearray(92)
    struct.pack_into(
        "<8sIIIIQQQQ16sQIII",
        hdr,
        0,
        GPT_SIG,
        0x00010000,
        92,
        0,
        0,
        1,
        backup_lba,
        first_usable,
        last_usable,
        dguid,
        2,
        128,
        ENTRY_SIZE,
        arr_crc,
    )
    struct.pack_into("<I", hdr, 16, _crc32(bytes(hdr)))

    mbr = bytearray(SECTOR_SIZE)
    mbr[510:512] = b"\x55\xAA"
    raw_head = bytes(mbr) + bytes(hdr).ljust(SECTOR_SIZE, b"\x00") + bytes(arr)
    raw_head = raw_head.ljust(34 * SECTOR_SIZE, b"\x00")
    return raw_head, part_ranges


def _simulate_relocate_script(script: str, disk: bytearray, bs: int = 16) -> None:
    """Execute dd commands in relocate.sh against an in-memory byte array (scaled sector size)."""
    dd_re = re.compile(
        r"dd if=(\S+) of=\$DEV bs=\$BS (?:skip=(\d+) )?seek=(\d+) count=(\d+) conv=notrunc"
    )
    for line in script.splitlines():
        m = dd_re.search(line)
        if not m:
            continue
        src_dev, skip_s, seek_s, count_s = m.groups()
        seek = int(seek_s)
        count = int(count_s)
        if src_dev == "/dev/zero":
            disk[seek * bs : (seek + count) * bs] = b"\x00" * (count * bs)
        else:
            skip = int(skip_s)
            data = bytes(disk[skip * bs : (skip + count) * bs])
            disk[seek * bs : (seek + count) * bs] = data


class TestGptResizer(unittest.TestCase):
    def test_byte_identical_to_ray9426_v5(self) -> None:
        if not os.path.isdir(REF_RESIZER_DIR):
            self.skipTest("Reference xz2c-partition-resizer not present")
        sys.path.insert(0, REF_RESIZER_DIR)
        try:
            import xz2c_gpt_resizer as ref  # type: ignore
        finally:
            sys.path.pop(0)

        raw_main, _ = make_synthetic_xz2c_gpt()
        for slot, target in (("a", 9648), ("a", 16384), ("b", 16384)):
            with self.subTest(slot=slot, target=target):
                ref_main, ref_bak, _, _ = ref.build_new_tables(raw_main, target, slot=slot)
                res = build_resized_tables(raw_main, target, slot=slot)
                self.assertEqual(res.main_bin, ref_main)
                self.assertEqual(res.backup_bin, ref_bak)

    def test_refuses_shrink_and_bad_crc(self) -> None:
        raw_main, _ = make_synthetic_xz2c_gpt()
        with self.assertRaises(GptError):
            build_resized_tables(raw_main, 3000, slot="a")
        with self.assertRaises(GptError):
            build_resized_tables(raw_main, 3648, slot="a")
        with self.assertRaises(GptError):
            build_resized_tables(raw_main, 9648, slot="a", disk_sectors=123456)

        corrupt = bytearray(raw_main)
        corrupt[SECTOR_SIZE + 20] ^= 0xFF
        with self.assertRaises(GptError):
            build_resized_tables(bytes(corrupt), 9648, slot="a")

    def test_relocate_disjoint_and_overlapping_preserve_all_bytes(self) -> None:
        raw_main, _ = make_synthetic_xz2c_gpt()

        for target_mib, expect_disjoint in ((9648, True), (4160, False)):
            with self.subTest(target_mib=target_mib):
                res = build_resized_tables(raw_main, target_mib, slot="a")
                self.assertEqual(res.is_disjoint, expect_disjoint)

                # Scale down sector size in simulation (16 bytes/sector) while keeping exact LBA math
                # Use compact synthetic moved_info for fast full-buffer verification when large,
                # or scale sectors by 1/256 (1 sector = 1 MiB) for exact end-to-end simulation.
                scale = 256
                scaled_moved = [
                    (name, old // scale, new // scale, max(1, cnt // scale))
                    for name, old, new, cnt in res.moved
                ]
                scaled_delta = res.delta_sectors // scale
                script = generate_relocate_script(scaled_moved, scaled_delta, res.sys_name)

                total_units = max(new + cnt for _, _, new, cnt in scaled_moved) + 16
                bs = 16
                disk = bytearray(total_units * bs)
                originals: dict[str, bytes] = {}
                for name, old, _, cnt in scaled_moved:
                    # Fill each partition with deterministic unique pattern
                    pattern = bytes(((i + len(name)) % 251) + 1 for i in range(cnt * bs))
                    disk[old * bs : (old + cnt) * bs] = pattern
                    originals[name] = pattern

                _simulate_relocate_script(script, disk, bs=bs)

                for name, _, new, cnt in scaled_moved:
                    actual = bytes(disk[new * bs : (new + cnt) * bs])
                    if name == "fsmetadata":
                        self.assertEqual(actual, b"\x00" * (cnt * bs))
                    else:
                        self.assertEqual(actual, originals[name], f"Data corruption in {name}")

    def test_both_slots_resize_and_relocate_simulation(self) -> None:
        raw_main, _ = make_synthetic_xz2c_gpt()

        for target_mib, expect_disjoint in ((9648, True), (16384, True), (4160, False)):
            with self.subTest(target_mib=target_mib):
                res = build_resized_tables(raw_main, target_mib, slot="both")
                self.assertEqual(res.sys_name, "system_a+b")
                self.assertEqual(res.is_disjoint, expect_disjoint)
                moved_names = [m[0] for m in res.moved]
                self.assertIn("system_b", moved_names)
                self.assertIn("oem_a", moved_names)
                self.assertIn("vendor_b", moved_names)

                scale = 256
                scaled_moved = [
                    (name, old // scale, new // scale, max(1, cnt // scale))
                    for name, old, new, cnt in res.moved
                ]
                scaled_delta = res.delta_sectors // scale
                script = generate_relocate_script(scaled_moved, scaled_delta, res.sys_name)

                total_units = max(new + cnt for _, _, new, cnt in scaled_moved) + 16
                bs = 16
                disk = bytearray(total_units * bs)
                originals: dict[str, bytes] = {}
                for name, old, _, cnt in scaled_moved:
                    pattern = bytes(((i + len(name)) % 251) + 1 for i in range(cnt * bs))
                    disk[old * bs : (old + cnt) * bs] = pattern
                    originals[name] = pattern

                _simulate_relocate_script(script, disk, bs=bs)

                for name, _, new, cnt in scaled_moved:
                    actual = bytes(disk[new * bs : (new + cnt) * bs])
                    if name == "fsmetadata":
                        self.assertEqual(actual, b"\x00" * (cnt * bs))
                    else:
                        self.assertEqual(actual, originals[name], f"Data corruption in {name}")

    def test_both_slots_when_a_already_expanded_and_shrink_refused(self) -> None:
        raw_main, _ = make_synthetic_xz2c_gpt()
        # First expand only system_a to 9648 MiB
        only_a = build_resized_tables(raw_main, 9648, slot="a")
        head_after_a = only_a.main_bin.ljust(34 * SECTOR_SIZE, b"\x00")

        # Now run slot="both" to 9648 MiB: should expand only system_b cleanly
        res_both = build_resized_tables(head_after_a, 9648, slot="both")
        self.assertEqual(res_both.sys_name, "system_a+b")
        moved_names = [m[0] for m in res_both.moved]
        self.assertNotIn("system_b", moved_names)
        self.assertIn("vendor_b", moved_names)

        # Trying to target 6000 MiB when system_a is already 9648 MiB must refuse shrinking
        with self.assertRaises(GptError):
            build_resized_tables(head_after_a, 6000, slot="both")

    def test_tiny_b_resize_and_relocate_simulation(self) -> None:
        raw_main, _ = make_synthetic_xz2c_gpt()

        for target_mib in (6144, 8192, 3648, 4160):
            with self.subTest(target_mib=target_mib):
                res = build_resized_tables(raw_main, target_mib, slot="tiny-b")
                self.assertEqual(res.sys_name, "system_a+tiny_b")
                self.assertEqual(len(res.zero_regions), 1)

                scale = 256
                scaled_moved = [
                    (name, old // scale, new // scale, max(1, cnt // scale))
                    for name, old, new, cnt in res.moved
                ]
                scaled_zero = tuple(
                    (zn, zs // scale, max(1, zc // scale))
                    for zn, zs, zc in res.zero_regions
                )
                scaled_delta = res.delta_sectors // scale
                script = generate_relocate_script(
                    scaled_moved, scaled_delta, res.sys_name, zero_regions=scaled_zero
                )

                max_old = max(old + cnt for _, old, _, cnt in scaled_moved)
                max_new = max(new + cnt for _, _, new, cnt in scaled_moved)
                max_zero = max(zs + zc for _, zs, zc in scaled_zero)
                total_units = max(max_old, max_new, max_zero) + 16
                bs = 16
                disk = bytearray(total_units * bs)
                originals: dict[str, bytes] = {}
                for name, old, _, cnt in scaled_moved:
                    pattern = bytes(((i + len(name)) % 251) + 1 for i in range(cnt * bs))
                    disk[old * bs : (old + cnt) * bs] = pattern
                    originals[name] = pattern

                _simulate_relocate_script(script, disk, bs=bs)

                for name, _, new, cnt in scaled_moved:
                    actual = bytes(disk[new * bs : (new + cnt) * bs])
                    if name == "fsmetadata":
                        self.assertEqual(actual, b"\x00" * (cnt * bs))
                    else:
                        self.assertEqual(actual, originals[name], f"Data corruption in {name}")

                for zn, zs, zc in scaled_zero:
                    actual_z = bytes(disk[zs * bs : (zs + zc) * bs])
                    self.assertEqual(actual_z, b"\x00" * (zc * bs), f"Zero region {zn} not cleared")


if __name__ == "__main__":
    unittest.main()
