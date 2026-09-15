import importlib.util
import tempfile
import unittest
from pathlib import Path

import numpy as np
import scipy.sparse as sp


PROJECT = Path(__file__).resolve().parents[1]
MODULE_PATH = PROJECT / "src" / "hex_core.py"


def tiny_graph():
    from sys import path

    path.insert(0, str(PROJECT / "src"))
    from substrate import Graph

    # W[post, pre]. Core neuron 0 directly reaches visual-projection neuron 3.
    csr = sp.csr_matrix(
        (
            np.array([1.0, -2.0, 1.0], dtype=np.float32),
            (np.array([3, 2, 4]), np.array([0, 1, 2])),
        ),
        shape=(6, 6),
    )
    return Graph(
        name="real",
        csr=csr,
        bodies=np.arange(10, 16),
        types=np.array(["L1", "L2", "intrinsic", "VP1", "VP2", "central"]),
        superclass=np.array(
            [
                "ol_intrinsic",
                "ol_intrinsic",
                "ol_intrinsic",
                "visual_projection",
                "visual_projection",
                "cb_intrinsic",
            ]
        ),
        subclass=np.array(["a", "b", "c", "d", "e", "f"]),
        nt=np.array(["acetylcholine", "gaba", "acetylcholine", "gaba", "acetylcholine", "gaba"]),
        sign=np.array([1, -1, 1, -1, 1, -1], dtype=np.float32),
        weight_unit="signed_mV",
        provenance={"kind": "fixture"},
    )


def load_hex_core():
    if not MODULE_PATH.exists():
        return None
    spec = importlib.util.spec_from_file_location("hex_core", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class HexCoreSelectionTests(unittest.TestCase):
    def test_selects_complete_hex_neurons_and_their_direct_vp_targets(self):
        module = load_hex_core()
        self.assertIsNotNone(module, "hex_core.py is missing")
        graph = tiny_graph()
        hex1 = np.array([1.0, 2.0, np.nan, np.nan, np.nan, np.nan])
        hex2 = np.array([5.0, 6.0, np.nan, np.nan, np.nan, np.nan])

        selected = module.select_hex_core_indices(graph, hex1, hex2)

        np.testing.assert_array_equal(selected, [0, 1, 3])

    def test_rejects_coordinate_arrays_not_aligned_to_graph(self):
        module = load_hex_core()
        self.assertIsNotNone(module, "hex_core.py is missing")
        graph = tiny_graph()

        with self.assertRaisesRegex(ValueError, "coordinate arrays"):
            module.select_hex_core_indices(
                graph,
                np.array([1.0]),
                np.array([1.0]),
            )

    def test_rejects_an_empty_anatomical_core(self):
        module = load_hex_core()
        self.assertIsNotNone(module, "hex_core.py is missing")
        graph = tiny_graph()

        with self.assertRaisesRegex(ValueError, "no complete hex coordinates"):
            module.select_hex_core_indices(
                graph,
                np.full(graph.n, np.nan),
                np.full(graph.n, np.nan),
            )


class InducedGraphTests(unittest.TestCase):
    def test_slices_matrix_and_all_annotations_in_selected_order(self):
        module = load_hex_core()
        self.assertIsNotNone(module, "hex_core.py is missing")
        graph = tiny_graph()
        selected = np.array([0, 1, 3], dtype=np.int64)

        core = module.induced_graph(graph, selected, name="hex_core_v1")

        expected = graph.csr[selected][:, selected]
        np.testing.assert_array_equal(core.csr.indptr, expected.indptr)
        np.testing.assert_array_equal(core.csr.indices, expected.indices)
        np.testing.assert_array_equal(core.csr.data, expected.data)
        np.testing.assert_array_equal(core.bodies, graph.bodies[selected])
        np.testing.assert_array_equal(core.types, graph.types[selected])
        np.testing.assert_array_equal(core.superclass, graph.superclass[selected])
        np.testing.assert_array_equal(core.subclass, graph.subclass[selected])
        np.testing.assert_array_equal(core.nt, graph.nt[selected])
        np.testing.assert_array_equal(core.sign, graph.sign[selected])
        self.assertEqual(core.provenance["parent_indices"], [0, 1, 3])

    def test_induced_graph_preserves_post_by_pre_spike_direction(self):
        module = load_hex_core()
        self.assertIsNotNone(module, "hex_core.py is missing")
        graph = tiny_graph()
        core = module.induced_graph(
            graph,
            np.array([0, 1, 3], dtype=np.int64),
            name="hex_core_v1",
        )

        from lif import LIF, Params

        sim = LIF(core, Params(w_syn=8.0, refractory=0.0))
        result = sim.run(
            {(0,): np.array([5000.0], dtype=np.float32)},
            steps=2,
            record={"target": np.array([2])},
            seed=0,
        )

        self.assertGreater(result["target"], 0.0)


class HexCorePersistenceTests(unittest.TestCase):
    def test_round_trip_preserves_wiring_annotations_and_provenance(self):
        module = load_hex_core()
        graph = tiny_graph()
        selected = np.array([0, 1, 3], dtype=np.int64)
        core = module.induced_graph(graph, selected, name="hex_core_v1")

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "hex_core_v1.npz"
            module.save_core(core, path)
            loaded = module.load_core(path)

            self.assertEqual(loaded.name, core.name)
            self.assertEqual(loaded.csr.shape, core.csr.shape)
            np.testing.assert_array_equal(loaded.csr.indptr, core.csr.indptr)
            np.testing.assert_array_equal(loaded.csr.indices, core.csr.indices)
            np.testing.assert_array_equal(loaded.csr.data, core.csr.data)
            for field in (
                "bodies",
                "types",
                "superclass",
                "subclass",
                "nt",
                "sign",
            ):
                np.testing.assert_array_equal(
                    getattr(loaded, field), getattr(core, field)
                )
            self.assertEqual(loaded.provenance, core.provenance)
            self.assertEqual(loaded.weight_unit, core.weight_unit)
            self.assertEqual(loaded.provenance["parent_indices"], [0, 1, 3])

            rows, cols = loaded.csr.nonzero()
            np.testing.assert_array_equal(
                np.sign(loaded.csr[rows, cols]).A1,
                loaded.sign[cols],
            )

    def test_save_refuses_to_overwrite_a_frozen_artifact(self):
        module = load_hex_core()
        graph = tiny_graph()
        core = module.induced_graph(graph, [0, 1, 3], name="hex_core_v1")

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "hex_core_v1.npz"
            module.save_core(core, path)

            with self.assertRaisesRegex(FileExistsError, "refusing to overwrite"):
                module.save_core(core, path)


if __name__ == "__main__":
    unittest.main()
