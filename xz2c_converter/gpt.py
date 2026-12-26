"""GPT parser, resizer, and overlap-safe relocation script generator.

Core GPT layout arithmetic and CRC32 recomputation are adapted from
xz2c-partition-resizer by zywro (https://github.com/Ray9426).
"""

from __future__ import annotations

import os
import struct
import zlib
from dataclasses import dataclass
from typing import Iterable

from .i18n import Translator

SECTOR_SIZE = 4096
ENTRY_SIZE = 128
GPT_SIG = b"EFI PART"
SECTORS_PER_MIB = 256
MIN_SYSTEM_MIB = 3648
MAX_SYSTEM_MIB = 16384
TINY_B_MIB = 64
PRESET_RECOMMENDED_MIB = 6144
PRESET_HEAVY_MIB = 8192
PRESET_STANDARD_MIB = 9648
PRESET_LARGE_MIB = 16384
GPT_DUMP_SECTORS = 34


def crc32(data: bytes) -> int:
    """Return unsigned 32-bit CRC32."""
    return zlib.crc32(data) & 0xFFFFFFFF


def sectors_to_mib(sectors: int) -> int:
    """Convert 4096-byte sector count to whole MiB."""
    return sectors * SECTOR_SIZE // 1024 // 1024


class GptError(ValueError):
    """Raised when GPT parsing, validation, or resizing fails."""


class GptTable:
    """4096-byte sector GPT parser and serializer."""

    def __init__(self, raw: bytes, base_lba: int = 0, label: str = "GPT", tr: Translator | None = None) -> None:
        self.raw = raw
        self.base_lba = base_lba
        self.label = label
        self._tr = tr or Translator("en")

        off = raw.find(GPT_SIG)
        if off < 0:
            raise GptError(self._tr.t("gpt_bad_sig"))

        (
            _,
            self.rev,
            self.hsize,
            self.hcrc,
            _,
            self.cur,
            self.backup,
            self.first,
            self.last,
            self.dguid,
            self.entlba,
            self.nent,
            self.esize,
            self.acrc,
        ) = struct.unpack("<8sIIIIQQQQ16sQIII", raw[off : off + 92])

        self.hdr_off = off
        self.intra = off - (self.cur - base_lba) * SECTOR_SIZE
        self.arr_off = (self.entlba - base_lba) * SECTOR_SIZE + self.intra
        need = self.nent * self.esize
        self.array = bytearray(raw[self.arr_off : self.arr_off + need])
        if len(self.array) != need:
            raise GptError(self._tr.t("gpt_incomplete_arr", need=need, got=len(self.array)))

        self.arr_sectors = max(1, (need + SECTOR_SIZE - 1) // SECTOR_SIZE)
        delta_arr = self.backup - (self.last + 1)
        if 1 <= delta_arr <= 16:
            self.arr_sectors = delta_arr

    def check(self) -> tuple[bool, bool]:
        """Return (header_crc_ok, array_crc_ok)."""
        hb = bytearray(self.raw[self.hdr_off : self.hdr_off + self.hsize])
        hb[16:20] = b"\x00" * 4
        return (
            crc32(bytes(hb)) == self.hcrc,
            crc32(bytes(self.array)) == self.acrc,
        )

    def entries(self) -> list[dict]:
        """Return non-empty partition entries."""
        out: list[dict] = []
        for i in range(self.nent):
            entry = self.array[i * self.esize : (i + 1) * self.esize]
            if entry[0:16] == b"\x00" * 16:
                continue
            start, end, attr = struct.unpack("<QQQ", entry[32:56])
            name = entry[56:128].decode("utf-16-le", "replace").split("\x00")[0]
            out.append(
                {
                    "num": i + 1,
                    "name": name,
                    "start": start,
                    "end": end,
                    "attr": attr,
                    "raw": bytes(entry),
                }
            )
        return out

    def update_entries(self, items: Iterable[dict]) -> None:
        """Update start/end LBAs in the in-memory partition entry array."""
        for it in items:
            idx = it["num"] - 1
            struct.pack_into("<QQ", self.array, idx * self.esize + 32, it["start"], it["end"])

    def array_crc(self) -> int:
        return crc32(bytes(self.array))

    def build_header(self, cur: int, backup: int, entlba: int, array_crc: int) -> bytes:
        h = bytearray(self.hsize)
        struct.pack_into(
            "<8sIIIIQQQQ16sQIII",
            h,
            0,
            GPT_SIG,
            self.rev,
            self.hsize,
            0,
            0,
            cur,
            backup,
            self.first,
            self.last,
            self.dguid,
            entlba,
            self.nent,
            self.esize,
            array_crc,
        )
        struct.pack_into("<I", h, 16, crc32(bytes(h)))
        return bytes(h)

    def _arr_padded(self) -> bytes:
        return bytes(self.array).ljust(self.arr_sectors * SECTOR_SIZE, b"\x00")

    def main_bin(self) -> bytes:
        mbr = self.raw[0:SECTOR_SIZE] if self.base_lba == 0 else b"\x00" * SECTOR_SIZE
        bk_lba = self.last + 1 + self.arr_sectors
        hdr = self.build_header(1, bk_lba, 2, self.array_crc())
        return mbr + hdr.ljust(SECTOR_SIZE, b"\x00") + self._arr_padded()

    def backup_bin(self) -> bytes:
        bk_lba = self.last + 1 + self.arr_sectors
        arr_lba = self.last + 1
        hdr = self.build_header(bk_lba, 1, arr_lba, self.array_crc())
        return self._arr_padded() + hdr.ljust(SECTOR_SIZE, b"\x00")


@dataclass(frozen=True)
class ResizeResult:
    """Outputs and metadata produced by build_resized_tables."""

    main_bin: bytes
    backup_bin: bytes
    sys_name: str
    cur_mib: int
    target_mib: int
    delta_sectors: int
    userdata_old_mib: int
    userdata_new_mib: int
    seek_lba: int
    arr_sectors: int
    main_count: int
    backup_count: int
    moved: list[tuple[str, int, int, int]]  # (name, old_start, new_start, count)
    is_disjoint: bool
    report_lines: list[str]
    zero_regions: tuple[tuple[str, int, int], ...] = ()


def build_resized_tables(
    raw_main: bytes,
    target_mib: int,
    slot: str = "both",
    disk_sectors: int | None = None,
    tr: Translator | None = None,
) -> ResizeResult:
    """Validate GPT, enlarge system_<slot> (or both / tiny-b), shift intermediate partitions, and recompute CRCs."""
    tr = tr or Translator("en")
    if slot not in ("a", "b", "both", "tiny-b"):
        raise GptError(tr.t("invalid_target_slot"))

    g = GptTable(raw_main, 0, "main", tr=tr)
    hok, aok = g.check()
    if slot == "both":
        sys_name = "system_a+b"
    elif slot == "tiny-b":
        sys_name = "system_a+tiny_b"
    else:
        sys_name = f"system_{slot}"
    lines = [tr.t("gpt_crc_status", hcrc="OK" if hok else "BAD", acrc="OK" if aok else "BAD")]

    parts = g.entries()
    idx = {p["name"]: p for p in parts}
    for k in ("system_a", "system_b", "userdata", "rddata"):
        if k in idx:
            p = idx[k]
            lines.append(f"{k}: LBA {p['start']}..{p['end']} = {sectors_to_mib(p['end'] - p['start'] + 1)} MiB")

    if not (hok and aok):
        raise GptError(tr.t("gpt_crc_failed"))
    if disk_sectors is not None and g.backup != disk_sectors - 1:
        raise GptError(tr.t("gpt_disk_mismatch", backup_lba=g.backup, disk_sectors=disk_sectors))

    target_sectors = target_mib * SECTORS_PER_MIB
    moved: list[dict] = []
    new_parts: list[dict] = []
    zero_regions: list[tuple[str, int, int]] = []

    if slot == "both":
        if "system_a" not in idx or "system_b" not in idx or "userdata" not in idx:
            raise GptError(tr.t("gpt_missing_parts", sys_name="system_a / system_b"))
        sa = idx["system_a"]
        sb = idx["system_b"]
        ud = idx["userdata"]
        if not (sa["end"] < sb["start"] and sb["end"] < ud["start"]):
            raise GptError(tr.t("gpt_bad_order", sys_name="system_a / system_b"))

        cur_a_sectors = sa["end"] - sa["start"] + 1
        cur_b_sectors = sb["end"] - sb["start"] + 1
        cur_mib = min(sectors_to_mib(cur_a_sectors), sectors_to_mib(cur_b_sectors))
        delta_a = target_sectors - cur_a_sectors
        delta_b = target_sectors - cur_b_sectors
        if delta_a < 0 or delta_b < 0:
            raise GptError(tr.t("gpt_no_shrink"))
        if delta_a == 0 and delta_b == 0:
            raise GptError(tr.t("gpt_same_size", target=target_mib, current=target_mib))

        delta = delta_a + delta_b
        sa_new = dict(sa)
        sa_new["end"] = sa["end"] + delta_a
        sb_new = dict(sb)
        sb_new["start"] = sb["start"] + delta_a
        sb_new["end"] = sb_new["start"] + target_sectors - 1
        ud_new = dict(ud)
        ud_new["start"] = ud["start"] + delta

        for p in parts:
            if delta_a > 0 and p["start"] > sa["end"] and p["end"] < sb["start"]:
                q = dict(p)
                q["start"] = p["start"] + delta_a
                q["end"] = p["end"] + delta_a
                moved.append(q)
            elif p["name"] == "system_b" and delta_a > 0:
                moved.append(sb_new)
            elif p["start"] > sb["end"] and p["end"] < ud["start"]:
                q = dict(p)
                q["start"] = p["start"] + delta
                q["end"] = p["end"] + delta
                moved.append(q)

        if not moved:
            raise GptError(tr.t("gpt_no_moved", sys_name=sys_name))

        moved_by_num = {m["num"]: m for m in moved}
        for p in parts:
            if p["name"] == "system_a":
                new_parts.append(sa_new)
            elif p["name"] == "system_b":
                new_parts.append(sb_new)
            elif p["name"] == "userdata":
                new_parts.append(ud_new)
            elif p["num"] in moved_by_num:
                new_parts.append(moved_by_num[p["num"]])
            else:
                new_parts.append(p)
    elif slot == "tiny-b":
        if "system_a" not in idx or "system_b" not in idx or "userdata" not in idx:
            raise GptError(tr.t("gpt_missing_parts", sys_name="system_a / system_b"))
        sa = idx["system_a"]
        sb = idx["system_b"]
        ud = idx["userdata"]
        if not (sa["end"] < sb["start"] and sb["end"] < ud["start"]):
            raise GptError(tr.t("gpt_bad_order", sys_name="system_a / system_b"))

        cur_a_sectors = sa["end"] - sa["start"] + 1
        cur_b_sectors = sb["end"] - sb["start"] + 1
        cur_mib = sectors_to_mib(cur_a_sectors)
        target_b_sectors = TINY_B_MIB * SECTORS_PER_MIB
        delta_a = target_sectors - cur_a_sectors
        delta_b = target_b_sectors - cur_b_sectors
        if delta_a < 0:
            raise GptError(tr.t("gpt_no_shrink"))
        if delta_a == 0 and delta_b == 0:
            raise GptError(tr.t("gpt_same_size", target=target_mib, current=cur_mib))

        delta = delta_a + delta_b
        sa_new = dict(sa)
        sa_new["end"] = sa["end"] + delta_a
        sb_new = dict(sb)
        sb_new["start"] = sb["start"] + delta_a
        sb_new["end"] = sb_new["start"] + target_b_sectors - 1
        ud_new = dict(ud)
        ud_new["start"] = ud["start"] + delta

        for p in parts:
            if delta_a != 0 and p["start"] > sa["end"] and p["end"] < sb["start"]:
                q = dict(p)
                q["start"] = p["start"] + delta_a
                q["end"] = p["end"] + delta_a
                moved.append(q)
            elif delta != 0 and p["start"] > sb["end"] and p["end"] < ud["start"]:
                q = dict(p)
                q["start"] = p["start"] + delta
                q["end"] = p["end"] + delta
                moved.append(q)

        if not moved:
            raise GptError(tr.t("gpt_no_moved", sys_name=sys_name))

        # Clear first 1 MiB of tiny system_b so no stale filesystem header remains
        zero_regions.append(("system_b(head)", sb_new["start"], min(SECTORS_PER_MIB, target_b_sectors)))

        moved_by_num = {m["num"]: m for m in moved}
        for p in parts:
            if p["name"] == "system_a":
                new_parts.append(sa_new)
            elif p["name"] == "system_b":
                new_parts.append(sb_new)
            elif p["name"] == "userdata":
                new_parts.append(ud_new)
            elif p["num"] in moved_by_num:
                new_parts.append(moved_by_num[p["num"]])
            else:
                new_parts.append(p)
    else:
        if sys_name not in idx or "userdata" not in idx:
            raise GptError(tr.t("gpt_missing_parts", sys_name=sys_name))

        sx = idx[sys_name]
        ud = idx["userdata"]
        if sx["start"] > ud["start"]:
            raise GptError(tr.t("gpt_bad_order", sys_name=sys_name))

        cur_sectors = sx["end"] - sx["start"] + 1
        cur_mib = sectors_to_mib(cur_sectors)
        delta = target_sectors - cur_sectors

        if delta == 0:
            raise GptError(tr.t("gpt_same_size", target=target_mib, current=cur_mib))
        if delta < 0:
            raise GptError(tr.t("gpt_no_shrink"))

        sx_new = dict(sx)
        sx_new["end"] = sx["end"] + delta

        for p in parts:
            if p["start"] > sx["end"] and p["end"] < ud["start"]:
                q = dict(p)
                q["start"] = p["start"] + delta
                q["end"] = p["end"] + delta
                moved.append(q)

        if not moved:
            raise GptError(tr.t("gpt_no_moved", sys_name=sys_name))

        ud_new = dict(ud)
        ud_new["start"] = ud["start"] + delta

        moved_by_num = {m["num"]: m for m in moved}
        for p in parts:
            if p["name"] == sys_name:
                new_parts.append(sx_new)
            elif p["name"] == "userdata":
                new_parts.append(ud_new)
            elif p["num"] in moved_by_num:
                new_parts.append(moved_by_num[p["num"]])
            else:
                new_parts.append(p)

    sorted_parts = sorted(new_parts, key=lambda x: x["start"])
    errs: list[str] = []
    for i in range(len(sorted_parts) - 1):
        if sorted_parts[i]["end"] >= sorted_parts[i + 1]["start"]:
            errs.append(tr.t("gpt_overlap", a=sorted_parts[i]["name"], b=sorted_parts[i + 1]["name"]))
    for p in sorted_parts:
        if p["start"] < g.first or p["end"] > g.last:
            errs.append(tr.t("gpt_oob", name=p["name"]))
        if p["end"] < p["start"]:
            errs.append(tr.t("gpt_neg", name=p["name"]))

    ud_old_mib = sectors_to_mib(ud["end"] - ud["start"] + 1)
    ud_new_mib = sectors_to_mib(ud_new["end"] - ud_new["start"] + 1)
    if ud_new_mib < 1024:
        errs.append(tr.t("gpt_userdata_small", mib=ud_new_mib))
    if errs:
        raise GptError(tr.t("gpt_validation_fail", errs="; ".join(errs)))

    g.update_entries(new_parts)
    main_bin = g.main_bin()
    backup_bin = g.backup_bin()

    hok1, aok1 = GptTable(main_bin, 0, "new-main", tr=tr).check()
    hok2, aok2 = GptTable(backup_bin, g.last + 1, "new-backup", tr=tr).check()
    if not all((hok1, aok1, hok2, aok2)):
        raise GptError(tr.t("gpt_self_check_fail"))

    old_by_num = {p["num"]: p for p in parts}
    moved_info = [
        (
            m["name"],
            old_by_num[m["num"]]["start"],
            m["start"],
            old_by_num[m["num"]]["end"] - old_by_num[m["num"]]["start"] + 1,
        )
        for m in moved
    ]
    has_backward = any(m[2] < m[1] for m in moved_info)
    is_disjoint = (not has_backward) and all(
        dst_end < src_start or dst_start > src_end
        for _, src_start, _, src_cnt in moved_info
        for src_end in (src_start + src_cnt - 1,)
        for _, _, dst_start, dst_cnt in moved_info
        for dst_end in (dst_start + dst_cnt - 1,)
    )

    delta_mib_val = abs(delta) * SECTOR_SIZE // 1048576
    delta_sign = "+" if delta >= 0 else "-"
    lines.append(
        tr.t(
            "gpt_resize_summary",
            sys_name=sys_name,
            cur=cur_mib,
            target=target_mib,
            delta_sign=delta_sign,
            delta_mib=delta_mib_val,
            moved_count=len(moved),
            ud_new=ud_new_mib,
        )
    )
    lines.append(tr.t("gpt_disjoint_yes") if is_disjoint else tr.t("gpt_disjoint_no"))

    return ResizeResult(
        main_bin=main_bin,
        backup_bin=backup_bin,
        sys_name=sys_name,
        cur_mib=cur_mib,
        target_mib=target_mib,
        delta_sectors=delta,
        userdata_old_mib=ud_old_mib,
        userdata_new_mib=ud_new_mib,
        seek_lba=g.last + 1,
        arr_sectors=g.arr_sectors,
        main_count=2 + g.arr_sectors,
        backup_count=1 + g.arr_sectors,
        moved=moved_info,
        is_disjoint=is_disjoint,
        report_lines=lines,
        zero_regions=tuple(zero_regions),
    )


def generate_relocate_script(
    moved_info: list[tuple[str, int, int, int]],
    delta: int,
    sys_name: str,
    zero_regions: tuple[tuple[str, int, int], ...] = (),
) -> str:
    """Generate an overlap-safe POSIX sh script to copy shifted partitions.

    Forward moves (new_start > old_start) are sorted by old_start descending
    and reverse-chunked if count > shift. Backward moves (new_start < old_start)
    are sorted by old_start ascending and forward-chunked if count > |shift|.
    """
    sign = "+" if delta >= 0 else ""
    lines = [
        "#!/bin/sh",
        f"# Generated by xz2c-converter for {sys_name} ({sign}{delta} sectors)",
        "DEV=/dev/block/sda",
        f"BS={SECTOR_SIZE}",
        "FAIL=0",
    ]

    forward_moves: list[tuple[str, int, int, int]] = []
    backward_moves: list[tuple[str, int, int, int]] = []
    zero_fsmeta: list[tuple[int, int]] = []

    for name, old_start, new_start, count in moved_info:
        if name == "userdata":
            lines.append("# skip userdata: formatted separately with mke2fs")
            continue
        if name == "fsmetadata":
            zero_fsmeta.append((new_start, count))
            continue
        if new_start > old_start:
            forward_moves.append((name, old_start, new_start, count))
        elif new_start < old_start:
            backward_moves.append((name, old_start, new_start, count))

    for name, old_start, new_start, count in sorted(forward_moves, key=lambda x: x[1], reverse=True):
        part_shift = new_start - old_start
        if count <= part_shift:
            lines.append(
                f'printf "  {name:<16} {old_start} -> {new_start}  "; '
                f"dd if=$DEV of=$DEV bs=$BS skip={old_start} seek={new_start} count={count} conv=notrunc 2>/dev/null "
                "&& echo OK || { echo FAIL; FAIL=1; }"
            )
        else:
            lines.append(f'printf "  {name:<16} {old_start} -> {new_start} (chunked)  "; ')
            lines.append("PART_OK=1")
            offset = count
            while offset > 0:
                chunk = min(part_shift, offset)
                offset -= chunk
                src_lba = old_start + offset
                dst_lba = new_start + offset
                lines.append(
                    f"dd if=$DEV of=$DEV bs=$BS skip={src_lba} seek={dst_lba} count={chunk} conv=notrunc 2>/dev/null "
                    "|| PART_OK=0"
                )
            lines.append('[ "$PART_OK" -eq 1 ] && echo OK || { echo FAIL; FAIL=1; }')

    for name, old_start, new_start, count in sorted(backward_moves, key=lambda x: x[1]):
        part_shift = old_start - new_start
        if count <= part_shift:
            lines.append(
                f'printf "  {name:<16} {old_start} -> {new_start}  "; '
                f"dd if=$DEV of=$DEV bs=$BS skip={old_start} seek={new_start} count={count} conv=notrunc 2>/dev/null "
                "&& echo OK || { echo FAIL; FAIL=1; }"
            )
        else:
            lines.append(f'printf "  {name:<16} {old_start} -> {new_start} (chunked)  "; ')
            lines.append("PART_OK=1")
            offset = 0
            while offset < count:
                chunk = min(part_shift, count - offset)
                src_lba = old_start + offset
                dst_lba = new_start + offset
                lines.append(
                    f"dd if=$DEV of=$DEV bs=$BS skip={src_lba} seek={dst_lba} count={chunk} conv=notrunc 2>/dev/null "
                    "|| PART_OK=0"
                )
                offset += chunk
            lines.append('[ "$PART_OK" -eq 1 ] && echo OK || { echo FAIL; FAIL=1; }')

    for new_start, count in zero_fsmeta:
        lines.append(
            f'printf "  {"fsmetadata(zero)":<16} -> {new_start}  "; '
            f"dd if=/dev/zero of=$DEV bs=$BS seek={new_start} count={count} conv=notrunc 2>/dev/null "
            "&& echo OK || { echo FAIL; FAIL=1; }"
        )

    for z_name, z_start, z_count in zero_regions:
        lines.append(
            f'printf "  {z_name:<16} -> {z_start}  "; '
            f"dd if=/dev/zero of=$DEV bs=$BS seek={z_start} count={z_count} conv=notrunc 2>/dev/null "
            "&& echo OK || { echo FAIL; FAIL=1; }"
        )

    lines.extend(
        [
            "sync",
            'echo "FAIL=$FAIL"',
            "echo RELOCATE_DONE",
        ]
    )
    return "\n".join(lines) + "\n"


def generate_flash_commands(res: ResizeResult) -> str:
    """Return human-readable recovery + fastboot command checklist."""
    if res.sys_name == "system_a+b":
        vb_cmd = (
            "fastboot flash vbmeta_a vbmeta.img --disable-verity --disable-verification\n"
            "fastboot flash vbmeta_b vbmeta.img --disable-verity --disable-verification\n"
            "fastboot flash boot_a boot.img"
        )
    elif res.sys_name == "system_a+tiny_b":
        vb_cmd = (
            "fastboot flash vbmeta_a vbmeta.img --disable-verity --disable-verification\n"
            "fastboot flash boot_a boot.img\n"
            "# NOTE: Stay on slot A (do NOT switch to slot B); flash ROM/GSI directly to system_a."
        )
    else:
        slot = res.sys_name.split("_")[-1]
        vb_cmd = (
            f"fastboot flash vbmeta_{slot} vbmeta.img --disable-verity --disable-verification\n"
            f"fastboot flash boot_{slot} boot.img"
        )
    return "\n".join(
        [
            f"# xz2c-converter command checklist ({res.sys_name} -> {res.target_mib} MiB)",
            "",
            "# 1) Write new GPT tables in recovery (TWRP / Lineage Recovery):",
            "adb push gpt_main_new.bin /tmp/",
            "adb push gpt_backup_new.bin /tmp/",
            f'adb shell "dd if=/tmp/gpt_main_new.bin of=/dev/block/sda bs={SECTOR_SIZE} count={res.main_count}"',
            f'adb shell "dd if=/tmp/gpt_backup_new.bin of=/dev/block/sda bs={SECTOR_SIZE} seek={res.seek_lba} count={res.backup_count}"',
            'adb shell "sync; blockdev --rereadpt /dev/block/sda"',
            "",
            "# 2) Relocate shifted partition data (CRITICAL - skipping causes boot loop):",
            "adb push relocate.sh /tmp/",
            'adb shell "sh /tmp/relocate.sh"',
            "# Confirm FAIL=0 and RELOCATE_DONE above.",
            "",
            "# 3) Format userdata as ext4 (NEVER use make_f2fs):",
            'adb shell "mke2fs -t ext4 -F -F /dev/block/bootdevice/by-name/userdata"',
            "",
            "# 4) In fastboot, flash vbmeta with verity/verification disabled, then boot:",
            vb_cmd,
            "fastboot reboot",
            "",
        ]
    )


def write_resize_artifacts(out_dir: str, res: ResizeResult) -> dict[str, str]:
    """Write gpt_main_new.bin, gpt_backup_new.bin, relocate.sh, flash_commands.txt."""
    os.makedirs(out_dir, exist_ok=True)
    paths = {
        "main": os.path.join(out_dir, "gpt_main_new.bin"),
        "backup": os.path.join(out_dir, "gpt_backup_new.bin"),
        "relocate": os.path.join(out_dir, "relocate.sh"),
        "commands": os.path.join(out_dir, "flash_commands.txt"),
    }
    with open(paths["main"], "wb") as f:
        f.write(res.main_bin)
    with open(paths["backup"], "wb") as f:
        f.write(res.backup_bin)
    reloc_text = generate_relocate_script(res.moved, res.delta_sectors, res.sys_name, zero_regions=res.zero_regions)
    with open(paths["relocate"], "w", encoding="utf-8", newline="\n") as f:
        f.write(reloc_text)
    with open(paths["commands"], "w", encoding="utf-8", newline="\n") as f:
        f.write(generate_flash_commands(res))
    return paths
