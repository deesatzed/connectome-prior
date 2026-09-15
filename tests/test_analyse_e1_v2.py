from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))


def write_json(path: Path, payload: dict) -> str:
    path.write_text(json.dumps(payload, indent=2) + "\n")
    return hashlib.sha256(path.read_bytes()).hexdigest()


class AnalyseTests(unittest.TestCase):
    def make_chain(self, root: Path) -> tuple[Path, Path]:
        results = root / "results"
        results.mkdir()
        protocol = results / "e1_v2_protocol_v6.json"
        gate = results / "e1_v2_signal_gate_v6.json"
        manifest = results / "e1_v2_null_manifest.json"
        protocol_hash = write_json(protocol, {"status": "FROZEN"})
        gate_hash = write_json(gate, {"gate": "PASSED"})
        nulls = {
            name: {str(t): {"artifact_sha256": f"{name}-{t}"} for t in (0, 1)}
            for name in ("degree", "cell_sign", "er")
        }
        manifest_hash = write_json(manifest, {"gate": "PASSED", "nulls": nulls})
        plan = results / "e1_v2_analysis_plan_v2.json"
        plan_hash = write_json(plan, {
            "status": "FROZEN",
            "inputs": {"protocol_sha256": protocol_hash,
                       "signal_gate_sha256": gate_hash,
                       "null_manifest_sha256": manifest_hash},
            "analysis": {
                "paired_seeds": list(range(5)), "topology_seeds": [0, 1],
                "topology_aggregation": "mean_null_accuracy_within_paired_seed",
                "primary_null": "degree",
                "null_roles": {"degree": "primary_topology_comparator",
                               "cell_sign": "mechanistic_sign_sensitivity",
                               "er": "destructive_sensitivity_control"},
                "conclusion_rule": {"whole_connectome": "UNTESTED"},
                "uncertainty": {"draws": 10000, "seed": 20260912},
                "endpoint": {"test_samples": 96},
            },
        })
        for seed in range(5):
            write_json(results / f"e1_v2_signal_v6_seed{seed}.json", {
                "run_status": "COMPLETE", "graph": "real", "seed": seed,
                "protocol_path": "results/e1_v2_protocol_v6.json",
                "weight_unit": "signed_mV", "engine_id": "sparse_alpha_lif_v1",
                "test_samples": 96, "held_out_accuracy": .4 + seed / 100,
                "stimulus_id": "shiu_poisson_v1", "dynamics": {"dt_ms": .1},
                "code_revision": "abc123", "elapsed_seconds": 1,
                "preflight": {"status": "PASSED", "soft_limit_mib": 6144,
                              "estimated_peak_mib": 40},
            })
            write_json(results / f"e1_v2_signal_v6_seed{seed}_resource.json", {
                "status": "COMPLETE", "exit_code": 0, "threads": 2,
                "memory_limit_mib": 8192, "peak_rss_mib": 100, "elapsed_seconds": 1,
            })
        for name, role in (("degree", "primary_topology_comparator"),
                           ("cell_sign", "mechanistic_sign_sensitivity"),
                           ("er", "destructive_sensitivity_control")):
            for topology in (0, 1):
                for seed in range(5):
                    stem = f"e1_v2_v6_{name}_topology{topology}_seed{seed}"
                    write_json(results / f"{stem}.json", {
                        "run_status": "COMPLETE", "graph": name, "null_role": role,
                        "topology_seed": topology, "seed": seed,
                        "graphs_loaded_in_process": 1, "graph_sha256": f"{name}-{topology}",
                        "weight_unit": "signed_mV", "engine_id": "sparse_alpha_lif_v1",
                        "protocol_sha256": protocol_hash, "analysis_plan_sha256": plan_hash,
                        "test_samples": 96, "held_out_accuracy": .5 + seed / 100,
                        "stimulus_id": "shiu_poisson_v1", "dynamics": {"dt_ms": .1},
                        "code_revision": "abc123", "elapsed_seconds": 1,
                        "preflight": {"status": "PASSED", "soft_limit_mib": 6144,
                                      "estimated_peak_mib": 40},
                    })
                    write_json(results / f"{stem}_resource.json", {
                        "status": "COMPLETE", "exit_code": 0, "threads": 2,
                        "memory_limit_mib": 8192, "peak_rss_mib": 100, "elapsed_seconds": 1,
                    })
        return plan, results

    def test_rejects_missing_unit(self):
        import analyse_e1_v2 as module
        with tempfile.TemporaryDirectory() as d:
            plan, results = self.make_chain(Path(d))
            (results / "e1_v2_v6_er_topology1_seed4.json").unlink()
            with self.assertRaises(FileNotFoundError):
                module.aggregate(plan, results, results / "out.json")

    def test_rejects_wrong_null_role(self):
        import analyse_e1_v2 as module
        with tempfile.TemporaryDirectory() as d:
            plan, results = self.make_chain(Path(d))
            path = results / "e1_v2_v6_degree_topology0_seed0.json"
            payload = json.loads(path.read_text()); payload["null_role"] = "wrong"
            write_json(path, payload)
            with self.assertRaises(ValueError):
                module.aggregate(plan, results, results / "out.json")

    def test_rejects_missing_scientific_provenance(self):
        import analyse_e1_v2 as module
        with tempfile.TemporaryDirectory() as d:
            plan, results = self.make_chain(Path(d))
            path = results / "e1_v2_v6_degree_topology0_seed0.json"
            payload = json.loads(path.read_text()); del payload["stimulus_id"]
            write_json(path, payload)
            with self.assertRaises(ValueError):
                module.aggregate(plan, results, results / "out.json")

    def test_summary_reports_hashes_peaks_and_frozen_statistics(self):
        import analyse_e1_v2 as module
        with tempfile.TemporaryDirectory() as d:
            plan, results = self.make_chain(Path(d))
            payload = module.aggregate(plan, results, results / "out.json")
            self.assertEqual("COMPLETE", payload["run_status"])
            self.assertEqual("UNTESTED", payload["whole_connectome"])
            self.assertEqual([], payload["missing_or_failed_units"])
            self.assertEqual(74, len(payload["input_hashes"]))
            self.assertIn("degree", payload["resource_peaks_mib"])
            self.assertEqual(10000, payload["summaries"]["degree"]["bootstrap_draws"])
            self.assertEqual(20260912, payload["summaries"]["degree"]["bootstrap_seed"])
