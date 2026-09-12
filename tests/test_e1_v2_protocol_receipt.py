"""The E1-v2 protocol freezer must fail closed on missing predecessors."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))


class E1V2ProtocolReceiptTests(unittest.TestCase):
    def test_freeze_refuses_missing_complete_memory_ladder_without_writing_output(self):
        from freeze_e1_v2_protocol import freeze_protocol

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            parity = root / "parity.json"
            parity.write_text(json.dumps({"gate": "PASSED"}))
            output = root / "protocol.json"
            with self.assertRaisesRegex(PermissionError, "memory ladder"):
                freeze_protocol(output=output, parity_receipt=parity, memory_ladder_receipt=root / "missing.json")
            self.assertFalse(output.exists())

    def test_freeze_rejects_a_protocol_missing_required_scientific_fields(self):
        from freeze_e1_v2_protocol import freeze_protocol

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            parity, ladder = root / "parity.json", root / "ladder.json"
            parity.write_text(json.dumps({"gate": "PASSED"}))
            ladder.write_text(json.dumps({"gate": "PASSED"}))
            with self.assertRaisesRegex(ValueError, "graph_hashes"):
                freeze_protocol(output=root / "protocol.json", parity_receipt=parity, memory_ladder_receipt=ladder, protocol={})
