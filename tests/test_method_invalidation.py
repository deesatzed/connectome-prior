"""Regression contract for the E1 historical-method invalidation receipt."""
from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
RECEIPT = ROOT / "results" / "e1_method_invalidation_2026-09-11.json"
STATUS_FILES = (
    ROOT / "docs" / "06-e1-status.md",
    ROOT / "docs" / "09-hex-core-status.md",
)


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class HistoricalMethodInvalidationTests(unittest.TestCase):
    def test_receipt_preserves_hashes_and_required_reasons(self) -> None:
        receipt = json.loads(RECEIPT.read_text())

        self.assertEqual(receipt["status"], "METHOD_INVALID")
        self.assertEqual(receipt["replacement_status"], "INCONCLUSIVE")
        self.assertTrue(receipt["immutable"])
        self.assertTrue(
            {
                "double_weight_scaling",
                "dynamics_mismatch",
                "gain_training_absent",
                "under_resolved_unstratified_evaluation",
                "invalid_statistical_decision",
            }.issubset(receipt["reasons"])
        )
        self.assertGreater(len(receipt["superseded_artifacts"]), 0)

        for artifact in receipt["superseded_artifacts"]:
            path = ROOT / artifact["path"]
            self.assertTrue(path.is_file(), artifact["path"])
            self.assertEqual(artifact["sha256"], sha256_file(path))

    def test_status_documents_use_method_invalid_classification(self) -> None:
        for path in STATUS_FILES:
            self.assertIn("INCONCLUSIVE / METHOD-INVALID", path.read_text())


if __name__ == "__main__":
    unittest.main()
