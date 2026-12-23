import tempfile
import unittest
from pathlib import Path

from cleanslate.scanner import scan_locations
from cleanslate.cleaner import clean_candidates


class CleanerTests(unittest.TestCase):
    def test_dry_run_preserves_file(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "candidate.tmp"
            target.write_text("temporary")
            scan = scan_locations([("test", root)])
            result = clean_candidates(scan.candidates, {"test": root}, dry_run=True)
            self.assertEqual(result.deleted, 0)
            self.assertTrue(target.exists())

    def test_selected_file_is_deleted_and_bytes_counted(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "candidate.tmp"
            target.write_bytes(b"temporary")
            scan = scan_locations([("test", root)])
            result = clean_candidates(scan.candidates, {"test": root}, dry_run=False)
            self.assertEqual(result.deleted, 1)
            self.assertEqual(result.reclaimed_bytes, len(b"temporary"))
            self.assertFalse(target.exists())

    def test_changed_file_is_skipped(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "candidate.tmp"
            target.write_text("before")
            scan = scan_locations([("test", root)])
            target.write_text("changed after scan")
            result = clean_candidates(scan.candidates, {"test": root}, dry_run=False)
            self.assertEqual(result.deleted, 0)
            self.assertGreaterEqual(result.skipped, 1)
            self.assertTrue(target.exists())

    def test_outside_root_is_skipped(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "approved"
            other = Path(directory) / "outside"
            root.mkdir()
            other.mkdir()
            target = other / "keep.me"
            target.write_text("do not delete")
            scan = scan_locations([("test", other)])
            result = clean_candidates(scan.candidates, {"test": root}, dry_run=False)
            self.assertEqual(result.deleted, 0)
            self.assertTrue(target.exists())


if __name__ == "__main__":
    unittest.main()
