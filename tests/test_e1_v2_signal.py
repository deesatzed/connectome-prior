"""Real-only E1-v2 signal runner predecessor and isolation contracts."""
from __future__ import annotations

import sys
import tempfile
import unittest
import json
from pathlib import Path
from unittest import mock

import numpy as np
import scipy.sparse as sp

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))


class E1V2SignalTests(unittest.TestCase):
    def test_runner_selects_the_latest_frozen_protocol(self):
        import e1_v2_signal as module

        self.assertEqual(module.DEFAULT_PROTOCOL.name, "e1_v2_protocol_v6.json")

    def test_cli_requires_one_seed_and_immutable_output_path(self):
        import e1_v2_signal as module

        args = module.parse_args(["--seed", "0", "--output", "receipt.json"])
        self.assertEqual(args.seed, 0)
        self.assertEqual(args.output, Path("receipt.json"))

    def test_result_paths_are_versioned_for_corrected_protocol(self):
        import e1_v2_signal as module

        self.assertEqual(
            module.result_path(4, results_dir=Path("receipts")).name,
            "e1_v2_signal_v6_seed4.json",
        )

    def test_missing_predecessor_blocks_before_any_graph_loader(self):
        import e1_v2_signal as module

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with mock.patch.object(module, "load_core") as loader:
                with self.assertRaises((FileNotFoundError, PermissionError)):
                    module.run_real_seed(
                        0,
                        parity=root / "missing",
                        ladder=root / "missing",
                        protocol=root / "missing",
                        attestation=root / "missing",
                        output=root / "out.json",
                    )
            loader.assert_not_called()

    def test_undeclared_seed_blocks_before_any_graph_loader(self):
        import e1_v2_signal as module

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            parity = root / "parity.json"
            ladder = root / "ladder.json"
            protocol = root / "protocol.json"
            attestation = root / "attestation.json"
            parity.write_text(json.dumps({"gate": "PASSED"}))
            ladder.write_text(json.dumps({"gate": "PASSED"}))
            protocol.write_text(json.dumps({"status": "FROZEN", "protocol": {"paired_seeds": [0]}}))
            attestation.write_text(json.dumps({"status": "ATTESTED"}))
            with mock.patch.object(module, "load_core") as loader:
                with self.assertRaisesRegex(ValueError, "not declared"):
                    module.run_real_seed(99, parity=parity, ladder=ladder, protocol=protocol, attestation=attestation)
            loader.assert_not_called()

    def test_existing_seed_receipt_blocks_before_any_graph_loader(self):
        import e1_v2_signal as module

        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "already-written.json"
            output.write_text("{}")
            with mock.patch.object(module, "load_core") as loader:
                with self.assertRaises(FileExistsError):
                    module.run_real_seed(0, output=output)
            loader.assert_not_called()

    def test_source_has_no_null_loader_or_null_graph_argument(self):
        import e1_v2_signal as module

        self.assertEqual(module.GRAPH_ID, "real")
        self.assertNotIn("load_null", (SRC / "e1_v2_signal.py").read_text())

    def test_named_projection_becomes_seeded_sparse_event_stream(self):
        import e1_v2_signal as module

        class RetinaFixture:
            def project_v1(self, image, rate_hz):
                from stimulus import project_retina_l1l2_v1
                return project_retina_l1l2_v1(np.array([0]), np.array([1]), np.array([1.0]), rate_hz)

        stream = module.events_for_image(
            RetinaFixture(), np.ones((2, 2)), seed=4, duration_ms=15.0, rate_hz=120.0
        )
        self.assertEqual(stream.adapter_id, "shiu_poisson_v1")
        self.assertEqual(stream.parameters["duration_ms"], 15.0)

    def test_sparse_features_use_frozen_per_image_seeds_and_readout_rates(self):
        import e1_v2_signal as module

        class RetinaFixture:
            def project_v1(self, image, rate_hz):
                from stimulus import project_retina_l1l2_v1
                return project_retina_l1l2_v1(np.array([0]), np.array([1]), np.array([1.0]), rate_hz)

        class SimulatorFixture:
            def __init__(self):
                self.calls = 0

            def run_events(self, *, events, duration_ms, gains):
                self.calls += 1
                return {"spike_counts": np.array([0, self.calls, self.calls + 1])}

        simulator = SimulatorFixture()
        features = module.sparse_features(
            simulator, RetinaFixture(), np.ones((2, 2, 2)), readout=np.array([1, 2]),
            sample_indices=np.array([0, 1]), paired_seed=7, duration_ms=10.0,
            rate_hz=120.0, gains=np.ones(3),
        )

        np.testing.assert_allclose(features, [[100.0, 200.0], [200.0, 300.0]])
        self.assertEqual(simulator.calls, 2)
        self.assertEqual(module.event_seed(7, 3), 7000003)

    def test_sparse_features_bind_event_seeds_to_original_dataset_indices(self):
        import e1_v2_signal as module

        class SimulatorFixture:
            def run_events(self, *, events, duration_ms, gains):
                return {"spike_counts": np.array([0, 1])}

        observed_seeds = []

        def event_fixture(retina, image, *, seed, duration_ms, rate_hz):
            observed_seeds.append(seed)
            return type("Stream", (), {"events": ()})()

        with mock.patch.object(module, "events_for_image", side_effect=event_fixture):
            module.sparse_features(
                SimulatorFixture(), object(), np.ones((2, 2, 2)),
                sample_indices=np.array([5, 8]), readout=np.array([1]),
                paired_seed=7, duration_ms=10.0, rate_hz=120.0, gains=np.ones(2),
            )

        self.assertEqual(observed_seeds, [7000005, 7000008])

    def test_type_scoped_gains_leave_other_sources_at_unity(self):
        import e1_v2_signal as module

        class GraphFixture:
            types = np.array(["L1", "L2", "T4", "other"])

        gains = module.gains_for_type_scope(
            GraphFixture(), type_scope=("L1", "T4"), candidate=np.array([0.5, 1.5])
        )

        np.testing.assert_allclose(gains, [0.5, 1.0, 1.5, 1.0])

    def test_train_fitted_validation_score_has_no_test_role_argument(self):
        import e1_v2_signal as module

        score = module.train_fitted_validation_accuracy(
            train_features=np.array([[0.0], [0.1], [0.9], [1.0]]),
            train_labels=np.array([0, 0, 1, 1]),
            validation_features=np.array([[0.05], [0.95]]),
            validation_labels=np.array([0, 1]),
            n_classes=2,
            ridge_alpha=1.0,
        )

        self.assertEqual(score, 1.0)

    def test_composed_execution_selects_gains_without_test_role_in_objective(self):
        import e1_v2_signal as module

        class GraphFixture:
            types = np.array(["L1", "vp"])

        class RetinaFixture:
            def project_v1(self, image, rate_hz):
                from stimulus import project_retina_l1l2_v1
                return project_retina_l1l2_v1(np.array([0]), np.array([1]), np.array([1.0]), rate_hz)

        class SimulatorFixture:
            def run_events(self, *, events, duration_ms, gains):
                return {"spike_counts": np.array([0, int(gains[0] >= 1.0)])}

        protocol = {
            "splits": {"train": [0, 1], "validation": [2], "test": [3]},
            "gain_parameterization": {"types": ["L1"]},
            "optimizer_budget": {"candidates": 1, "seed": 4},
            "stimulus_adapter": {"duration_ms": 10.0, "rate_hz": 120.0},
            "readout": {"ridge_alpha": 1.0},
        }
        result = module.execute_frozen_signal(
            GraphFixture(), RetinaFixture(), SimulatorFixture(), np.ones((4, 2, 2)),
            np.array([0, 1, 0, 1]), readout=np.array([1]), paired_seed=0,
            protocol=protocol, n_classes=2,
        )

        self.assertEqual(len(result["gain_evaluations"]), 1)
        self.assertIn("held_out_accuracy", result)

    def test_runner_preflights_then_writes_one_real_seed_receipt(self):
        import e1_v2_signal as module

        class GraphFixture:
            n = 3
            csr = sp.csr_matrix((3, 3))
            types = np.array(["L1", "L2", "vp"])
            superclass = np.array(["ol_sensory", "ol_sensory", "visual_projection"])
            weight_unit = "signed_mV"

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            parity, ladder, protocol, attestation, output = [root / name for name in ("p.json", "l.json", "protocol.json", "a.json", "out.json")]
            parity.write_text(json.dumps({"gate": "PASSED"}))
            ladder.write_text(json.dumps({"gate": "PASSED"}))
            protocol.write_text(json.dumps({"status": "FROZEN", "protocol": {
                "paired_seeds": [0], "graph_hashes": {"bounded_core": "hash"},
                "dataset": {"task": "orientation", "samples": 4, "seed": 1},
                "stimulus_adapter": {"id": "shiu_poisson_v1", "duration_ms": 10.0, "dt_ms": 0.1},
                "readout": {"population": "visual_projection"},
            }}))
            attestation.write_text(json.dumps({"status": "ATTESTED"}))
            graph = GraphFixture()
            with mock.patch.object(module, "attested_unit", return_value="signed_mV"), \
                 mock.patch.object(module, "load_core", return_value=graph), \
                 mock.patch.object(module, "sha256_file", return_value="hash"), \
                 mock.patch.object(module, "preflight_lif", return_value={"status": "PASSED"}) as preflight, \
                 mock.patch.object(module, "Retina", return_value=object()), \
                 mock.patch.object(module, "SparseAlphaLIF", return_value=object()) as sparse_engine, \
                 mock.patch.object(module, "dataset", return_value=(np.zeros((4, 2, 2)), np.array([0, 1, 0, 1]))), \
                 mock.patch.object(module, "execute_frozen_signal", return_value={"held_out_accuracy": 0.5, "gain_evaluations": []}):
                sparse_engine.engine_id = "sparse_alpha_lif_v1"
                receipt = module.run_real_seed(0, parity=parity, ladder=ladder, protocol=protocol, attestation=attestation, output=output)
            self.assertEqual(receipt["run_status"], "COMPLETE")
            self.assertIn("dynamics", receipt)
            self.assertIn("code_revision", receipt)
            self.assertTrue(output.exists())
            preflight.assert_called_once()
