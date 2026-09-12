import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


PROJECT = Path(__file__).resolve().parents[1]
SAFE_RUN = PROJECT / "src" / "safe_run.py"


class SafeRunTests(unittest.TestCase):
    def run_safe(self, *args, timeout=10):
        with tempfile.TemporaryDirectory() as temp_dir:
            return subprocess.run(
                [
                    sys.executable,
                    str(SAFE_RUN),
                    "--lock-file",
                    str(Path(temp_dir) / "safe-run.lock"),
                    *args,
                ],
                cwd=PROJECT,
                text=True,
                capture_output=True,
                timeout=timeout,
            )

    def test_runs_small_command_with_thread_caps(self):
        result = self.run_safe(
            "--memory-mib",
            "256",
            "--",
            sys.executable,
            "-c",
            "import os; print(os.environ['OMP_NUM_THREADS'])",
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "2")

    def test_writes_an_immutable_resource_receipt(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            receipt = root / "resource.json"
            command = [sys.executable, "-c", "print('receipt-test')"]
            result = subprocess.run(
                [
                    sys.executable,
                    str(SAFE_RUN),
                    "--lock-file",
                    str(root / "safe-run.lock"),
                    "--receipt",
                    str(receipt),
                    "--memory-mib",
                    "256",
                    "--",
                    *command,
                ],
                cwd=PROJECT,
                text=True,
                capture_output=True,
                timeout=10,
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            payload = json.loads(receipt.read_text())
            self.assertEqual(payload["exit_code"], 0)
            self.assertEqual(payload["status"], "COMPLETE")
            self.assertEqual(payload["memory_limit_mib"], 256)
            self.assertEqual(payload["threads"], 2)
            self.assertEqual(payload["command"], command)
            self.assertGreaterEqual(payload["peak_rss_mib"], 0)
            self.assertGreaterEqual(payload["elapsed_seconds"], 0)

            again = subprocess.run(
                [
                    sys.executable,
                    str(SAFE_RUN),
                    "--lock-file",
                    str(root / "safe-run-2.lock"),
                    "--receipt",
                    str(receipt),
                    "--",
                    sys.executable,
                    "-c",
                    "print('must not run')",
                ],
                cwd=PROJECT,
                text=True,
                capture_output=True,
                timeout=10,
            )
            self.assertNotEqual(again.returncode, 0)
            self.assertIn("REFUSING_TO_OVERWRITE_RESOURCE_RECEIPT", again.stderr)
            self.assertNotIn("must not run", again.stdout)

    def test_kills_process_tree_above_combined_rss_limit(self):
        result = self.run_safe(
            "--memory-mib",
            "64",
            "--poll-seconds",
            "0.02",
            "--",
            sys.executable,
            "-c",
            "import time; x=bytearray(160*1024*1024); time.sleep(5)",
        )

        self.assertEqual(result.returncode, 125, result.stderr)
        self.assertIn("MEMORY_LIMIT_EXCEEDED", result.stderr)

    def test_refuses_to_overlap_an_existing_guarded_job(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            lock_file = Path(temp_dir) / "safe-run.lock"
            first = subprocess.Popen(
                [
                    sys.executable,
                    str(SAFE_RUN),
                    "--lock-file",
                    str(lock_file),
                    "--memory-mib",
                    "256",
                    "--",
                    sys.executable,
                    "-c",
                    "import time; time.sleep(2)",
                ],
                cwd=PROJECT,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            try:
                for _ in range(100):
                    if lock_file.exists() and lock_file.read_text().strip():
                        break
                    import time

                    time.sleep(0.01)

                second = subprocess.run(
                    [
                        sys.executable,
                        str(SAFE_RUN),
                        "--lock-file",
                        str(lock_file),
                        "--memory-mib",
                        "256",
                        "--",
                        sys.executable,
                        "-c",
                        "print('must not run')",
                    ],
                    cwd=PROJECT,
                    text=True,
                    capture_output=True,
                    timeout=5,
                )
                self.assertEqual(second.returncode, 73, second.stderr)
                self.assertIn("ANOTHER_GUARDED_JOB_IS_RUNNING", second.stderr)
                self.assertNotIn("must not run", second.stdout)
            finally:
                first.terminate()
                first.communicate(timeout=5)


if __name__ == "__main__":
    unittest.main()
