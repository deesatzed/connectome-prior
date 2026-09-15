"""
Retinotopic stimulus projection onto the fly's 892 hex columns.

The optic lobe assigns each column a pair of axial hex coordinates. L1 and L2
are the lamina monopolar cells directly postsynaptic to photoreceptors R1-R6;
L1 leads the ON pathway and L2 the OFF pathway. Driving those two populations
is the standard way to inject an image without modelling phototransduction.

Hex coordinates come from the upstream MaleCNS annotation table, which is
read-only CC-BY data and is not redistributed here.

Measured geometry (see docs/05-e1-results.md):
  892 distinct hex columns, hex1 in [1,36], hex2 in [1,39]
  L1 1,767 / L2 1,767 neurons carry a column assignment (both eyes)
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from substrate import Graph

ANNOTATIONS = Path(
    "/Volumes/WS4TB/cosflyBU/flycoinrh/data/body-annotations.feather"
)


class Retina:
    """Maps a unit-square image onto L1 (ON) and L2 (OFF) lamina cells."""

    def __init__(self, g: Graph, annotations: Path = ANNOTATIONS):
        import pandas as pd

        a = (
            pd.read_feather(annotations)
            .drop_duplicates("bodyId")
            .set_index("bodyId")
        )
        h1 = a["assignedOlHex1"].reindex(g.bodies).to_numpy().astype(float)
        h2 = a["assignedOlHex2"].reindex(g.bodies).to_numpy().astype(float)
        has = ~(np.isnan(h1) | np.isnan(h2))

        self.on_idx = np.flatnonzero(has & (g.types == "L1"))
        self.off_idx = np.flatnonzero(has & (g.types == "L2"))

        # Axial hex -> cartesian, then normalised to the unit square.
        def uv(idx):
            x = h1[idx] + 0.5 * h2[idx]
            y = h2[idx] * (np.sqrt(3) / 2)
            return x, y

        ax, ay = uv(np.concatenate([self.on_idx, self.off_idx]))
        self.x0, self.x1 = ax.min(), ax.max()
        self.y0, self.y1 = ay.min(), ay.max()

        self.on_uv = self._to_uv(h1[self.on_idx], h2[self.on_idx])
        self.off_uv = self._to_uv(h1[self.off_idx], h2[self.off_idx])
        self.n_columns = len(
            set(zip(h1[has].astype(int).tolist(), h2[has].astype(int).tolist()))
        )

    def _to_uv(self, h1, h2):
        x = h1 + 0.5 * h2
        y = h2 * (np.sqrt(3) / 2)
        u = (x - self.x0) / max(self.x1 - self.x0, 1e-9)
        v = (y - self.y0) / max(self.y1 - self.y0, 1e-9)
        return np.stack([u, v], axis=1).astype(np.float32)

    def sample(self, img: np.ndarray, uv: np.ndarray) -> np.ndarray:
        """Nearest-neighbour sample of a (H, W) image at unit-square points."""
        h, w = img.shape
        c = np.clip((uv[:, 0] * (w - 1)).round().astype(int), 0, w - 1)
        r = np.clip(((1 - uv[:, 1]) * (h - 1)).round().astype(int), 0, h - 1)
        return img[r, c].astype(np.float32)

    def drive(self, img: np.ndarray, rate_hz: float = 120.0) -> dict:
        """Turn an image into Poisson drive rates for L1 and L2.

        L1 (ON) responds to luminance, L2 (OFF) to its complement. Both receive
        the same contrast signal with opposite polarity, which is the minimal
        honest stand-in for the ON/OFF split without modelling the photoreceptor
        cascade.
        """
        projection = self.project_v1(img, rate_hz)
        return {
            tuple(self.on_idx): projection.rates_hz[: len(self.on_idx)],
            tuple(self.off_idx): projection.rates_hz[len(self.on_idx) :],
        }

    def project_v1(self, img: np.ndarray, rate_hz: float = 120.0):
        """Return the named L1-luminance/L2-complement projection receipt."""
        from stimulus import project_retina_l1l2_v1

        v = np.clip(img, 0.0, 1.0)
        return project_retina_l1l2_v1(
            self.on_idx,
            self.off_idx,
            self.sample(v, self.on_uv),
            rate_hz,
        )
