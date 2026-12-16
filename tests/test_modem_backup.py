"""Unit tests for backup EFS checks and modem helpers."""

from __future__ import annotations

import os
import tempfile
import unittest

from xz2c_converter.backup import EFS_ALL_ZERO_2MIB_MD5, check_efs_files_health, compute_file_hashes, file_is_all_zero
from xz2c_converter.modem import IMS_CUST_PROPS, merge_cust_prop, parse_pstore_panics


class TestModemAndBackup(unittest.TestCase):
    def test_efs_all_zero_detection(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            zero_2mib = b"\x00" * (2 * 1024 * 1024)
            for name in ("modemst1.img", "modemst2.img", "fsg.img"):
                with open(os.path.join(td, name), "wb") as f:
                    f.write(zero_2mib)

            _, md5, _ = compute_file_hashes(os.path.join(td, "modemst1.img"))
            self.assertEqual(md5, EFS_ALL_ZERO_2MIB_MD5)
            self.assertTrue(file_is_all_zero(os.path.join(td, "modemst1.img")))

            healthy, bad = check_efs_files_health(td)
            self.assertFalse(healthy)
            self.assertEqual(sorted(bad), ["fsg", "modemst1", "modemst2"])

    def test_efs_healthy_distinct_files(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            for idx, name in enumerate(("modemst1.img", "modemst2.img", "fsg.img"), start=1):
                with open(os.path.join(td, name), "wb") as f:
                    f.write(bytes([idx]) * 4096)

            healthy, bad = check_efs_files_health(td)
            self.assertTrue(healthy)
            self.assertEqual(bad, [])

    def test_parse_pstore_panics(self) -> None:
        sample = (
            "[12.345] subsys-restart: Resetting the SoC - modem crashed.\n"
            "[12.346] Kernel panic - not syncing: Fatal error on the modem\n"
        )
        hits = parse_pstore_panics(sample)
        self.assertIn("subsys-restart", hits)
        self.assertIn("modem crashed", hits)
        self.assertIn("Kernel panic", hits)
        self.assertEqual(parse_pstore_panics("normal boot log line\n"), [])

    def test_merge_cust_prop_idempotent(self) -> None:
        initial = "# Sony OEM\npersist.dbg.volte_avail_ovr=1\n"
        merged1, added1 = merge_cust_prop(initial)
        self.assertEqual(added1, len(IMS_CUST_PROPS) - 1)
        for k, v in IMS_CUST_PROPS:
            self.assertIn(f"{k}={v}", merged1)

        merged2, added2 = merge_cust_prop(merged1)
        self.assertEqual(added2, 0)
        self.assertEqual(merged2, merged1)


if __name__ == "__main__":
    unittest.main()
