"""History file durability: atomic save, .bak fallback after a truncated write."""

import json
import os
import tempfile
import unittest
from unittest.mock import patch

import persistent_history as ph


class PersistentHistoryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = os.path.join(tmp.name, "published_history.json")
        self.bak = self.path + ".bak"
        for name, value in (("HISTORY_FILE", self.path), ("HISTORY_BAK", self.bak)):
            patcher = patch.object(ph, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_truncated_file_falls_back_to_backup(self):
        with open(self.bak, "w", encoding="utf-8") as f:
            json.dump({"abc": {"expire_ts": None}}, f)
        with open(self.path, "w", encoding="utf-8") as f:
            f.write('{"abc": {"expire_')

        self.assertEqual(ph.load_history(), {"abc": {"expire_ts": None}})
        self.assertTrue(ph.is_published("abc"))

    def test_both_corrupt_returns_empty(self):
        with open(self.bak, "w", encoding="utf-8") as f:
            f.write("{")
        with open(self.path, "w", encoding="utf-8") as f:
            f.write("{")

        self.assertEqual(ph.load_history(), {})

    def test_save_replaces_atomically_and_keeps_previous_copy(self):
        ph.save_history({"one": {"expire_ts": None}})
        ph.save_history({"two": {"expire_ts": None}})

        with open(self.path, "r", encoding="utf-8") as f:
            self.assertEqual(json.load(f), {"two": {"expire_ts": None}})
        with open(self.bak, "r", encoding="utf-8") as f:
            self.assertEqual(json.load(f), {"one": {"expire_ts": None}})
        self.assertFalse(os.path.exists(self.path + ".tmp"))


if __name__ == "__main__":
    unittest.main()
