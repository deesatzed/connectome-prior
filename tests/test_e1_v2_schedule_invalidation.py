"""Preserve schedule-invalid E1-v2 outcome receipts without overwriting them."""
from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path


SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))


class E1V2ScheduleInvalidationTests(unittest.TestCase):
    def test_invalidation_hash_binds_every_completed_v5_outcome_and_resource(self):
        import invalidate_e1_v2_schedule as module

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            outcome = root / "e1_v2_degree_topology0_seed0.json"
            resource = root / "e1_v2_degree_topology0_seed0_resource.json"
            outcome.write_text(json.dumps({"run_status": "COMPLETE"}))
            resource.write_text(json.dumps({"status": "COMPLETE", "exit_code": 0}))
            output = root / "invalidation.json"

            receipt = module.write_invalidation(results_dir=root, output=output)

            self.assertEqual(receipt["status"], "METHOD_INVALID")
            self.assertEqual(receipt["reason"], "role_local_event_seed_indices")
            self.assertEqual(receipt["replacement_protocol"], "e1_v2_protocol_v6.json")
            self.assertEqual(len(receipt["superseded_artifacts"]), 2)
            hashes = {item["path"]: item["sha256"] for item in receipt["superseded_artifacts"]}
            self.assertEqual(hashes[outcome.name], hashlib.sha256(outcome.read_bytes()).hexdigest())
            self.assertEqual(hashes[resource.name], hashlib.sha256(resource.read_bytes()).hexdigest())

    def test_invalidation_refuses_overwrite(self):
        import invalidate_e1_v2_schedule as module

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            output = root / "invalidation.json"
            output.write_text("{}")
            with self.assertRaises(FileExistsError):
                module.write_invalidation(results_dir=root, output=output)


if __name__ == "__main__":
    unittest.main()
