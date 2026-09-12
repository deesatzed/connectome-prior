"""Hash-bound unit attestations prevent silent graph-unit assumptions."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path


SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))

from attest_graph_units import attested_unit, sha256_file, write_attestation  # noqa: E402
from dynamics import SIGNED_MV, WeightUnitError  # noqa: E402


class GraphUnitAttestationTests(unittest.TestCase):
    def test_attestation_binds_artifact_and_upstream_builder_hashes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            artifact = root / "fixture.npz"
            artifact.write_bytes(b"fixture graph bytes")
            builder = root / "build_graph.py"
            builder.write_text("MV_PER_SYNAPSE = 0.275\n")
            output = root / "attestation.json"

            receipt = write_attestation(
                output,
                artifacts=[artifact],
                upstream_builder=builder,
                workspace_root=root,
            )

            self.assertEqual(receipt["status"], "ATTESTED")
            self.assertEqual(receipt["weight_unit"], SIGNED_MV)
            self.assertEqual(receipt["raw_synapse_mv"], 0.275)
            self.assertEqual(receipt["upstream_builder_sha256"], sha256_file(builder))
            self.assertEqual(receipt["artifacts"][0]["path"], "fixture.npz")
            self.assertEqual(receipt["artifacts"][0]["sha256"], sha256_file(artifact))
            self.assertEqual(attested_unit(artifact, receipt, workspace_root=root), SIGNED_MV)

            on_disk = json.loads(output.read_text())
            self.assertEqual(on_disk, receipt)
            with self.assertRaisesRegex(FileExistsError, "refusing to overwrite"):
                write_attestation(
                    output,
                    artifacts=[artifact],
                    upstream_builder=builder,
                    workspace_root=root,
                )

    def test_unknown_or_unitless_artifact_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            known = root / "known.npz"
            unknown = root / "unknown.npz"
            known.write_bytes(b"known")
            unknown.write_bytes(b"unknown")
            builder = root / "build_graph.py"
            builder.write_text("MV_PER_SYNAPSE = 0.275\n")
            receipt = write_attestation(
                root / "attestation.json",
                artifacts=[known],
                upstream_builder=builder,
                workspace_root=root,
            )

            with self.assertRaises(WeightUnitError):
                attested_unit(unknown, receipt, workspace_root=root)


if __name__ == "__main__":
    unittest.main()
