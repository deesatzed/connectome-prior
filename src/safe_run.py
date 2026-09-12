#!/usr/bin/env python3
"""Run one scientific job with a fail-closed process-tree memory ceiling."""

from __future__ import annotations

import argparse
import ctypes
import fcntl
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path


EXIT_MEMORY_LIMIT = 125
EXIT_MONITOR_FAILURE = 126
EXIT_ALREADY_RUNNING = 73
EXIT_RECEIPT_EXISTS = 74

THREAD_ENV_VARS = (
    "OMP_NUM_THREADS",
    "OPENBLAS_NUM_THREADS",
    "MKL_NUM_THREADS",
    "VECLIB_MAXIMUM_THREADS",
    "NUMEXPR_NUM_THREADS",
)


def process_group_rss_kib(process_group_id: int) -> int:
    """Return combined resident memory for every member of a process group."""
    class ProcTaskInfo(ctypes.Structure):
        _fields_ = [
            ("virtual_size", ctypes.c_uint64),
            ("resident_size", ctypes.c_uint64),
            ("total_user", ctypes.c_uint64),
            ("total_system", ctypes.c_uint64),
            ("threads_user", ctypes.c_uint64),
            ("threads_system", ctypes.c_uint64),
            ("policy", ctypes.c_int32),
            ("faults", ctypes.c_int32),
            ("pageins", ctypes.c_int32),
            ("cow_faults", ctypes.c_int32),
            ("messages_sent", ctypes.c_int32),
            ("messages_received", ctypes.c_int32),
            ("syscalls_mach", ctypes.c_int32),
            ("syscalls_unix", ctypes.c_int32),
            ("context_switches", ctypes.c_int32),
            ("thread_count", ctypes.c_int32),
            ("running_thread_count", ctypes.c_int32),
            ("priority", ctypes.c_int32),
        ]

    libproc = ctypes.CDLL("/usr/lib/libproc.dylib", use_errno=True)
    libproc.proc_listallpids.argtypes = [ctypes.c_void_p, ctypes.c_int]
    libproc.proc_listallpids.restype = ctypes.c_int
    libproc.proc_pidinfo.argtypes = [
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_uint64,
        ctypes.c_void_p,
        ctypes.c_int,
    ]
    libproc.proc_pidinfo.restype = ctypes.c_int

    capacity = max(libproc.proc_listallpids(None, 0) + 256, 1024)
    pids = (ctypes.c_int * capacity)()
    count = libproc.proc_listallpids(pids, ctypes.sizeof(pids))
    if count <= 0:
        raise OSError(ctypes.get_errno(), "proc_listallpids failed")

    total_bytes = 0
    for pid in pids[:count]:
        try:
            if os.getpgid(pid) != process_group_id:
                continue
        except (ProcessLookupError, PermissionError):
            continue
        info = ProcTaskInfo()
        size = libproc.proc_pidinfo(
            pid,
            4,  # PROC_PIDTASKINFO
            0,
            ctypes.byref(info),
            ctypes.sizeof(info),
        )
        if size == ctypes.sizeof(info):
            total_bytes += info.resident_size
    return total_bytes // 1024


def terminate_process_group(process: subprocess.Popen, grace_seconds: float = 1.0) -> None:
    """Stop the full job tree, escalating to SIGKILL when necessary."""
    try:
        os.killpg(process.pid, signal.SIGTERM)
    except ProcessLookupError:
        return

    try:
        process.wait(timeout=grace_seconds)
        return
    except subprocess.TimeoutExpired:
        pass

    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    process.wait()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Serialize a job and kill its entire process group at an RSS ceiling."
    )
    parser.add_argument(
        "--memory-mib",
        type=int,
        default=8192,
        help="Combined resident-memory ceiling for the job tree (default: 8192 MiB).",
    )
    parser.add_argument(
        "--poll-seconds",
        type=float,
        default=0.25,
        help="Memory sampling interval (default: 0.25 seconds).",
    )
    parser.add_argument(
        "--threads",
        type=int,
        default=2,
        help="Forced BLAS/OpenMP thread count (default: 2).",
    )
    parser.add_argument(
        "--lock-file",
        type=Path,
        default=Path("results/safe-run.lock"),
        help="Lock used to prevent overlapping guarded jobs.",
    )
    parser.add_argument(
        "--receipt",
        type=Path,
        help="Write an immutable JSON receipt with peak RSS and exit status.",
    )
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args(argv)

    if args.command[:1] == ["--"]:
        args.command = args.command[1:]
    if not args.command:
        parser.error("a command is required after --")
    if args.memory_mib <= 0:
        parser.error("--memory-mib must be positive")
    if not 0.01 <= args.poll_seconds <= 5.0:
        parser.error("--poll-seconds must be between 0.01 and 5.0")
    if args.threads <= 0:
        parser.error("--threads must be positive")
    return args


def run(args: argparse.Namespace) -> int:
    started = time.monotonic()
    if args.receipt is not None and args.receipt.exists():
        print(
            f"REFUSING_TO_OVERWRITE_RESOURCE_RECEIPT path={args.receipt}",
            file=sys.stderr,
            flush=True,
        )
        return EXIT_RECEIPT_EXISTS

    def finish(exit_code: int, status: str, peak_kib: int = 0) -> int:
        if args.receipt is not None:
            args.receipt.parent.mkdir(parents=True, exist_ok=True)
            payload = {
                "status": status,
                "exit_code": int(exit_code),
                "memory_limit_mib": int(args.memory_mib),
                "peak_rss_mib": round(peak_kib / 1024, 1),
                "elapsed_seconds": round(time.monotonic() - started, 3),
                "threads": int(args.threads),
                "poll_seconds": float(args.poll_seconds),
                "command": list(args.command),
            }
            args.receipt.write_text(json.dumps(payload, indent=2) + "\n")
        return int(exit_code)

    args.lock_file.parent.mkdir(parents=True, exist_ok=True)
    with args.lock_file.open("a+", encoding="utf-8") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print("ANOTHER_GUARDED_JOB_IS_RUNNING", file=sys.stderr, flush=True)
            return finish(EXIT_ALREADY_RUNNING, "ALREADY_RUNNING")

        lock.seek(0)
        lock.truncate()
        lock.write(f"guard_pid={os.getpid()} command={args.command!r}\n")
        lock.flush()

        env = os.environ.copy()
        for name in THREAD_ENV_VARS:
            env[name] = str(args.threads)
        env["PYTHONUNBUFFERED"] = "1"

        process = subprocess.Popen(
            args.command,
            env=env,
            start_new_session=True,
        )
        ceiling_kib = args.memory_mib * 1024
        peak_kib = 0

        try:
            while process.poll() is None:
                try:
                    rss_kib = process_group_rss_kib(process.pid)
                except (OSError, subprocess.SubprocessError, ValueError) as error:
                    terminate_process_group(process)
                    print(f"MEMORY_MONITOR_FAILED error={error}", file=sys.stderr, flush=True)
                    return finish(EXIT_MONITOR_FAILURE, "MONITOR_FAILED", peak_kib)

                peak_kib = max(peak_kib, rss_kib)
                if rss_kib > ceiling_kib:
                    terminate_process_group(process)
                    print(
                        "MEMORY_LIMIT_EXCEEDED "
                        f"rss_mib={rss_kib / 1024:.1f} "
                        f"limit_mib={args.memory_mib} "
                        f"command={args.command!r}",
                        file=sys.stderr,
                        flush=True,
                    )
                    return finish(EXIT_MEMORY_LIMIT, "MEMORY_LIMIT_EXCEEDED", peak_kib)
                time.sleep(args.poll_seconds)
        except KeyboardInterrupt:
            terminate_process_group(process)
            return finish(130, "INTERRUPTED", peak_kib)

        print(
            f"SAFE_RUN_COMPLETE exit={process.returncode} peak_rss_mib={peak_kib / 1024:.1f}",
            file=sys.stderr,
            flush=True,
        )
        status = "COMPLETE" if process.returncode == 0 else "COMMAND_FAILED"
        return finish(int(process.returncode), status, peak_kib)


def main(argv: list[str] | None = None) -> int:
    return run(parse_args(argv))


if __name__ == "__main__":
    raise SystemExit(main())
