"""
Visual task battery for E1.

Tasks are primitives the fly optic lobe demonstrably computes -- orientation,
motion direction, looming. Choosing tasks the fly has no circuit for would rig
the comparison toward the nulls; choosing these gives the measured connectome a
fair chance to show a structural prior if it has one.

Each task yields (image, label) pairs. Images are unit-square luminance maps
sampled onto the 892 hex columns by retina.Retina.
"""
from __future__ import annotations

import numpy as np

SIZE = 32


def _blank():
    return np.zeros((SIZE, SIZE), dtype=np.float32)


def oriented_bar(rng, orientation: int, width=6):
    """A bright bar at one of 4 orientations, random position and phase."""
    img = _blank()
    yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32)
    cx, cy = rng.uniform(8, 24), rng.uniform(8, 24)
    theta = orientation * np.pi / 4.0
    # signed distance from a line through (cx, cy) at angle theta
    d = -(xx - cx) * np.sin(theta) + (yy - cy) * np.cos(theta)
    img[np.abs(d) < width / 2.0] = 1.0
    img += rng.normal(0, 0.05, img.shape).astype(np.float32)
    return np.clip(img, 0, 1)


def moving_edge(rng, direction: int, phase=None):
    """An edge displaced along one of 4 directions.

    A single frame carries the direction only through edge position and
    polarity, so this is a static proxy for motion rather than true motion
    -- honest naming matters: the LIF here integrates one frame, not a sequence.
    """
    img = _blank()
    yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32)
    phase = rng.uniform(10, 22) if phase is None else phase
    if direction == 0:      # bright on the right
        img[xx > phase] = 1.0
    elif direction == 1:    # bright on the left
        img[xx < phase] = 1.0
    elif direction == 2:    # bright below
        img[yy > phase] = 1.0
    else:                   # bright above
        img[yy < phase] = 1.0
    img += rng.normal(0, 0.05, img.shape).astype(np.float32)
    return np.clip(img, 0, 1)


def looming(rng, label: int):
    """A disc, large (looming) or small (receding), at random position."""
    img = _blank()
    yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32)
    cx, cy = rng.uniform(10, 22), rng.uniform(10, 22)
    radius = rng.uniform(9, 13) if label == 1 else rng.uniform(2, 5)
    img[((xx - cx) ** 2 + (yy - cy) ** 2) < radius**2] = 1.0
    img += rng.normal(0, 0.05, img.shape).astype(np.float32)
    return np.clip(img, 0, 1)


TASKS = {
    "orientation": {"n_classes": 4, "fn": oriented_bar},
    "edge_position": {"n_classes": 4, "fn": moving_edge},
    "looming": {"n_classes": 2, "fn": looming},
}


def dataset(task: str, n: int, seed: int = 0):
    """(images, labels) for a task, class-balanced."""
    spec = TASKS[task]
    rng = np.random.default_rng(seed)
    labels = np.tile(np.arange(spec["n_classes"]), n // spec["n_classes"] + 1)[:n]
    rng.shuffle(labels)
    imgs = np.stack([spec["fn"](rng, int(c)) for c in labels])
    return imgs, labels
