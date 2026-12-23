import tempfile
import unittest
from pathlib import Path
from cleanslate.scanner import scan_locations, format_bytes


class ScannerTests(unittest.TestCase):
    def test_scan_is_read_only(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            f = root / "candidate.tmp"
            f.write_bytes(b"12345")
            result = scan_locations([("test", root)])
            self.assertEqual(result.total_files, 1)
            self.assertEqual(result.total_bytes, 5)
            self.assertTrue(f.exists())

    def test_empty(self):
        with tempfile.TemporaryDirectory() as directory:
            self.assertEqual(scan_locations([("test", Path(directory))]).total_files, 0)

    def test_format_bytes(self):
        self.assertEqual(format_bytes(0), "0 B")
        self.assertEqual(format_bytes(1024), "1.0 KB")


if __name__ == "__main__":
    unittest.main()
