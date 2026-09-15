"""Outcome-free declared settings for the bounded-core E1-v2 experiment."""
from __future__ import annotations

import numpy as np

from e1_protocol import frozen_stratified_splits
from pathways import VISUAL_PATHWAY, budget, pathway_types
from tasks import dataset


TASK = "orientation"
SPLIT_SEED = 20260912
PAIRED_SEEDS = [0, 1, 2, 3, 4]
TOPOLOGY_NULL_SEEDS = [0, 1]


def build_protocol(graph, *, graph_hashes: dict[str, str]) -> dict:
    """Build static protocol data without evaluating a graph or null outcome."""
    # 384 gives each of the four orientation classes 96 samples, so all three
    # frozen roles retain exact class balance under the 50/25/25 split.
    _, labels = dataset(TASK, 384, seed=SPLIT_SEED)
    splits = frozen_stratified_splits(labels, seed=SPLIT_SEED)
    types = pathway_types(graph, VISUAL_PATHWAY)
    return {
        "graph_hashes": dict(graph_hashes),
        "dataset": {"task": TASK, "samples": 384, "seed": SPLIT_SEED},
        "retained_input_coverage": {"scope": VISUAL_PATHWAY, "gain_type_count": int(len(types)), "gain_budget": budget(graph, VISUAL_PATHWAY)},
        "stimulus_adapter": {"id": "shiu_poisson_v1", "projection_id": "project_retina_l1l2_v1", "direct_voltage_amplitude_mv": 68.75, "rate_hz": 120.0, "duration_ms": 15.0, "dt_ms": 0.1, "event_seed_schedule": "paired_seed_times_1000000_plus_original_dataset_index"},
        "gain_parameterization": {"scope": "outgoing weights by frozen visual-pathway type", "types": types.tolist()},
        "optimizer": "bounded_validation_candidate_search_v1",
        "optimizer_budget": {"candidates": 32, "seed": SPLIT_SEED, "candidate_bounds": [0.5, 1.5], "selection_role": "validation_only"},
        "splits": splits.receipt(),
        "paired_seeds": PAIRED_SEEDS,
        "topology_null_seeds": TOPOLOGY_NULL_SEEDS,
        "baselines": splits.majority_baselines(labels),
        "readout": {"population": "visual_projection", "feature": "spike_rate_hz", "standardization": "train_only", "classifier": "ridge_v1", "ridge_alpha": 1.0, "fit_role": "train_only"},
        "primary_endpoint": {"metric": "held_out_accuracy", "comparison": "paired real-minus-null per seed", "task": TASK, "test_samples": int(len(splits.test))},
        "uncertainty_method": {"method": "paired bootstrap", "draws": 10000, "seed": SPLIT_SEED, "no_iqr_equivalence_rule": True},
        "abort_rules": {"signal_gate": {"aggregation": "every_paired_seed", "metric": "held_out_accuracy", "baseline_role": "test", "minimum_margin": 0.05}, "on_failure": "BLOCKED; no null generation or tuning", "memory": "exit 125 or preflight above 6144 MiB blocks scale-up"},
        "resource_ladder": "results/lif_memory_ladder_v1.json",
    }
