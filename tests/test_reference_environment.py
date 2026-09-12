"""The semantic oracle runs only in a small, pinned Brian2 environment."""
from __future__ import annotations

import sys
import unittest
import importlib.util
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from reference_environment import (  # noqa: E402
    PINNED_BRIAN2,
    PINNED_NUMPY,
    PINNED_PYTHON,
    PINNED_SCIPY,
    PINNED_SETUPTOOLS,
    read_environment_pins,
    runtime_receipt,
)


class ReferenceEnvironmentSpecTests(unittest.TestCase):
    def test_minimal_environment_pins_the_archived_reference_versions(self) -> None:
        pins = read_environment_pins(ROOT / "environment-reference.yml")

        self.assertEqual(PINNED_PYTHON, "3.10")
        self.assertEqual(PINNED_BRIAN2, "2.5.1")
        self.assertEqual(PINNED_NUMPY, "1.22.3")
        self.assertEqual(PINNED_SCIPY, "1.8.1")
        self.assertEqual(PINNED_SETUPTOOLS, "67.8.0")
        self.assertEqual(pins["python"], PINNED_PYTHON)
        self.assertEqual(pins["brian2"], PINNED_BRIAN2)
        self.assertEqual(pins["numpy"], PINNED_NUMPY)
        self.assertEqual(pins["scipy"], PINNED_SCIPY)
        self.assertEqual(pins["setuptools"], PINNED_SETUPTOOLS)

    @unittest.skipUnless(importlib.util.find_spec("brian2"), "requires isolated Brian2 reference environment")
    def test_runtime_receipt_imports_the_pinned_brian2_package(self) -> None:
        receipt = runtime_receipt()

        self.assertEqual(receipt["brian2_runtime_version"], PINNED_BRIAN2)


if __name__ == "__main__":
    unittest.main()
