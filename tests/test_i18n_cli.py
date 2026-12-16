"""Unit tests for EN/VI localization parity and CLI offline flow."""

from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
import unittest

from tests.test_gpt import make_synthetic_xz2c_gpt
from xz2c_converter.adb import DeviceInfo
from xz2c_converter.cli import main as cli_main
from xz2c_converter.i18n import STRINGS, Translator
from xz2c_converter.workflow import is_known_xz2c

PLACEHOLDER_RE = re.compile(r"\{([a-zA-Z0-9_]+)(?::[^}]*)?\}")


class TestI18nAndCli(unittest.TestCase):
    def test_en_vi_key_and_placeholder_parity(self) -> None:
        en_keys = set(STRINGS["en"].keys())
        vi_keys = set(STRINGS["vi"].keys())
        self.assertEqual(en_keys, vi_keys, "EN and VI translation keys must match")

        for key in en_keys:
            en_ph = set(PLACEHOLDER_RE.findall(STRINGS["en"][key]))
            vi_ph = set(PLACEHOLDER_RE.findall(STRINGS["vi"][key]))
            self.assertEqual(en_ph, vi_ph, f"Placeholder mismatch in key '{key}'")

        tr_vi = Translator("vi")
        self.assertIn("Chuyen doi", tr_vi.t("app_title", version="1.0.0"))

    def test_cli_resize_offline_smoke(self) -> None:
        raw_main, _ = make_synthetic_xz2c_gpt()
        with tempfile.TemporaryDirectory() as td:
            head = os.path.join(td, "gpt_head.bin")
            out_dir = os.path.join(td, "out")
            with open(head, "wb") as f:
                f.write(raw_main)

            rc = cli_main(
                ["--lang", "vi", "resize-offline", "--main", head, "--slot", "a", "--system-mib", "9648", "--out-dir", out_dir]
            )
            self.assertEqual(rc, 0)
            for fname in ("gpt_main_new.bin", "gpt_backup_new.bin", "relocate.sh", "flash_commands.txt"):
                self.assertTrue(os.path.isfile(os.path.join(out_dir, fname)))

    def test_is_known_xz2c_lineage_recovery(self) -> None:
        dev = DeviceInfo(
            serial="s",
            state="recovery",
            model="Xperia XZ2 Compact",
            device="xz2c",
            product="xz2c",
            by_name_dir="/dev/block/by-name",
        )
        self.assertTrue(is_known_xz2c(dev))
        other = DeviceInfo(
            serial="s2",
            state="recovery",
            model="Pixel 7",
            device="panther",
            product="panther",
            by_name_dir="/dev/block/by-name",
        )
        self.assertFalse(is_known_xz2c(other))

    def test_cli_help_subprocess(self) -> None:
        proc = subprocess.run(
            [sys.executable, "main.py", "--help"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        self.assertEqual(proc.returncode, 0)
        self.assertIn("resize-offline", proc.stdout)
        self.assertIn("resize-live", proc.stdout)


if __name__ == "__main__":
    unittest.main()
