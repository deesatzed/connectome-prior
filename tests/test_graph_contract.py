import sys
import unittest
from pathlib import Path

import numpy as np
import scipy.sparse as sp


SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))

from lif import LIF, Params
from nulls import cell_sign_shuffled, degree_preserving, erdos_renyi
from substrate import Graph
from verify import verify


def graph_from_edges(name, n, pre, post, magnitude, sign):
    pre = np.asarray(pre, dtype=np.int32)
    post = np.asarray(post, dtype=np.int32)
    magnitude = np.asarray(magnitude, dtype=np.float32)
    sign = np.asarray(sign, dtype=np.float32)
    # Canonical storage contract: W[post, pre].
    csr = sp.csr_matrix(
        (magnitude * sign[pre], (post, pre)),
        shape=(n, n),
        dtype=np.float32,
    )
    labels = np.array([f"t{i}" for i in range(n)])
    return Graph(
        name=name,
        csr=csr,
        bodies=np.arange(n),
        types=labels,
        superclass=np.full(n, "tiny"),
        subclass=np.full(n, "tiny"),
        nt=np.where(sign > 0, "acetylcholine", "gaba"),
        sign=sign,
        weight_unit="signed_mV",
        provenance={"kind": "fixture"},
    )


class GraphDirectionTests(unittest.TestCase):
    def test_degree_names_follow_post_by_pre_storage(self):
        graph = graph_from_edges(
            "real",
            n=4,
            pre=[0, 0, 2],
            post=[1, 2, 3],
            magnitude=[1, 1, 1],
            sign=[1, -1, -1, 1],
        )

        np.testing.assert_array_equal(graph.in_degree(), [0, 1, 1, 1])
        np.testing.assert_array_equal(graph.out_degree(), [2, 0, 1, 0])

    def test_lif_propagates_from_column_pre_to_row_post(self):
        graph = graph_from_edges(
            "real",
            n=2,
            pre=[0],
            post=[1],
            magnitude=[8],
            sign=[1, 1],
        )
        sim = LIF(graph, Params(w_syn=1.0, refractory=0.0))

        result = sim.run(
            {(0,): np.array([5000.0], dtype=np.float32)},
            steps=2,
            record={"source": np.array([0]), "target": np.array([1])},
            seed=0,
        )

        self.assertGreater(result["source"], 0.0)
        self.assertGreater(result["target"], 0.0)


class DegreeNullTests(unittest.TestCase):
    def setUp(self):
        n = 12
        sign = np.where(np.arange(n) % 2 == 0, 1.0, -1.0)
        pre = np.repeat(np.arange(n), 2)
        post = np.concatenate(
            [((np.arange(n) + 1) % n)[:, None], ((np.arange(n) + 4) % n)[:, None]],
            axis=1,
        ).reshape(-1)
        self.real = graph_from_edges(
            "real",
            n=n,
            pre=pre,
            post=post,
            magnitude=np.tile([1.0, 2.0], n),
            sign=sign,
        )

    def test_degree_rewire_preserves_each_presynaptic_neurons_sign(self):
        null = degree_preserving(self.real, seed=7, swaps_per_edge=4, block=31)
        coo = null.csr.tocoo()

        np.testing.assert_array_equal(
            np.sign(coo.data),
            self.real.sign[coo.col],
        )
        np.testing.assert_array_equal(null.in_degree(), self.real.in_degree())
        np.testing.assert_array_equal(null.out_degree(), self.real.out_degree())

    def test_verifier_requires_presynaptic_sign_consistency_for_degree_null(self):
        null = degree_preserving(self.real, seed=7, swaps_per_edge=4, block=31)
        coo = null.csr.tocoo()
        coo.data[0] *= -1
        broken = null.with_csr("degree", coo.tocsr(), null.provenance)

        checks = verify(broken, self.real)
        by_name = {check.name: check for check in checks}
        self.assertIn("presynaptic sign remains biological", by_name)
        self.assertFalse(by_name["presynaptic sign remains biological"].ok)

    def test_independent_degree_topology_seeds_produce_distinct_wiring(self):
        first = degree_preserving(self.real, seed=7, swaps_per_edge=10, block=31)
        second = degree_preserving(self.real, seed=8, swaps_per_edge=10, block=31)

        self.assertFalse(
            np.array_equal(first.csr.indices, second.csr.indices)
            and np.array_equal(first.csr.indptr, second.csr.indptr)
            and np.array_equal(first.csr.data, second.csr.data)
        )


class CausalNullContractTests(unittest.TestCase):
    def setUp(self):
        self.real = graph_from_edges(
            "real", n=6, pre=[0, 0, 1, 2, 3, 4], post=[1, 2, 3, 4, 5, 0],
            magnitude=[1, 2, 3, 4, 5, 6], sign=[1, -1, 1, -1, 1, -1],
        )

    def test_cell_sign_null_preserves_neuron_counts_and_assigns_one_source_sign(self):
        null = cell_sign_shuffled(self.real, seed=2)
        coo = null.csr.tocoo()

        np.testing.assert_array_equal(np.sort(null.sign), np.sort(self.real.sign))
        np.testing.assert_array_equal(np.sign(coo.data), null.sign[coo.col])
        checks = {check.name: check for check in verify(null, self.real)}
        self.assertTrue(checks["neuron-level E/I counts preserved"].ok)
        self.assertIn("edge-level E/I counts measured", checks)

    def test_verifier_requires_annotation_arrays_to_match_elementwise(self):
        broken = Graph(
            name="degree", csr=self.real.csr, bodies=self.real.bodies,
            types=np.roll(self.real.types, 1), superclass=self.real.superclass,
            subclass=self.real.subclass, nt=self.real.nt, sign=self.real.sign,
            weight_unit=self.real.weight_unit, provenance={"swaps_attempted": 60},
        )
        checks = {check.name: check for check in verify(broken, self.real)}
        self.assertFalse(checks["annotation arrays match elementwise"].ok)

    def test_er_is_explicitly_a_destructive_sensitivity_control(self):
        null = erdos_renyi(self.real, seed=3)
        self.assertEqual(null.provenance["role"], "destructive_sensitivity_control")


class ExternalDriveTests(unittest.TestCase):
    def test_poisson_hit_forces_a_spike_in_the_driven_neuron(self):
        graph = graph_from_edges(
            "real",
            n=1,
            pre=[],
            post=[],
            magnitude=[],
            sign=[1],
        )
        sim = LIF(graph, Params(refractory=0.0))

        result = sim.run(
            {(0,): np.array([5000.0], dtype=np.float32)},
            steps=1,
            record={"input": np.array([0])},
            seed=0,
        )

        self.assertEqual(result["input"], 5000.0)


if __name__ == "__main__":
    unittest.main()
