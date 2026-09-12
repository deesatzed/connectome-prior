import sys
import inspect
import subprocess
import unittest
from pathlib import Path


SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))

import e1

SAFE_RUN = SRC / "safe_run.py"


def result_with_median(median):
    return {
        "chance": 0.25,
        "summary": {
            "15": {"median": 0.27},
            "240": {"median": median},
        },
    }


class SignalGateTests(unittest.TestCase):
    def test_chance_level_real_result_stops_before_nulls(self):
        gate = getattr(e1, "passes_signal_gate", None)
        remaining = getattr(e1, "nulls_after_signal_gate", None)

        self.assertTrue(callable(gate), "passes_signal_gate is missing")
        self.assertTrue(callable(remaining), "nulls_after_signal_gate is missing")
        result = result_with_median(0.29)
        self.assertFalse(gate(result))
        self.assertEqual(remaining(result), [])

    def test_real_result_above_margin_unlocks_serial_null_order(self):
        gate = getattr(e1, "passes_signal_gate", None)
        remaining = getattr(e1, "nulls_after_signal_gate", None)

        self.assertTrue(callable(gate), "passes_signal_gate is missing")
        self.assertTrue(callable(remaining), "nulls_after_signal_gate is missing")
        self.assertIn("phase0_gate_passed", inspect.signature(remaining).parameters)
        result = result_with_median(0.31)
        self.assertTrue(gate(result))
        self.assertEqual(
            remaining(result, phase0_gate_passed=True),
            ["degree", "signshuf", "er"],
        )

    def test_revoked_phase0_blocks_nulls_even_when_signal_passes(self):
        remaining = getattr(e1, "nulls_after_signal_gate", None)

        self.assertTrue(callable(remaining), "nulls_after_signal_gate is missing")
        self.assertIn("phase0_gate_passed", inspect.signature(remaining).parameters)
        self.assertEqual(
            remaining(result_with_median(0.31), phase0_gate_passed=False),
            [],
        )


class RidgeMemoryTests(unittest.TestCase):
    def test_low_sample_high_dimensional_fit_stays_below_192_mib(self):
        code = (
            "import sys; "
            f"sys.path.insert(0, {str(SRC)!r}); "
            "import numpy as np; from e1 import ridge_fit; "
            "x=np.zeros((8,8000), dtype=np.float32); "
            "y=np.arange(8, dtype=np.int64)%4; "
            "w=ridge_fit(x,y,4); "
            "assert w.shape == (8001,4)"
        )
        result = subprocess.run(
            [
                sys.executable,
                str(SAFE_RUN),
                "--memory-mib",
                "192",
                "--poll-seconds",
                "0.01",
                "--lock-file",
                "/tmp/connectome-prior-ridge-test.lock",
                "--",
                sys.executable,
                "-c",
                code,
            ],
            cwd=SRC.parent,
            text=True,
            capture_output=True,
            timeout=20,
        )

        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
