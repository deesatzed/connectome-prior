"""Completed ladder receipts aggregate only when every required rung passed."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))


class MemoryLadderAggregateTests(unittest.TestCase):
    def test_aggregate_requires_each_named_result_and_resource_receipt(self):
        from aggregate_memory_ladder import aggregate

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            names = ("tiny", "reference_tiny")
            for name in names:
                (root / f"{name}.json").write_text(json.dumps({"status": "PASSED", "rung": name}))
                (root / f"{name}_resource.json").write_text(json.dumps({"status": "COMPLETE", "exit_code": 0, "peak_rss_mib": 1.0}))
            receipt = aggregate(output=root / "aggregate.json", rung_files=[(name, root / f"{name}.json", root / f"{name}_resource.json") for name in names])
            self.assertEqual(receipt["gate"], "PASSED")
