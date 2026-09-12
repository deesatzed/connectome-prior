# Connectome-prior agent rules

Read `docs/07-resource-safety.md` before running any experiment.

## Mandatory resource gate

- Never run a full-connectome Python, NumPy, SciPy, or training command directly.
- Never use `nohup`, `&`, or a background task for a scientific workload.
- Run exactly one scientific workload at a time through:

  ```sh
  python3 src/safe_run.py --memory-mib 8192 -- \
    /Users/o2satz/miniforge3/envs/py313/bin/python3 <script> <arguments>
  ```

- The 8 GiB limit applies to the combined resident memory of the complete
  process group, not just its parent process.
- Exit 125 means the memory guard stopped the job. Treat it as a failed run;
  diagnose and reduce the workload before retrying.
- Do not raise the 8 GiB ceiling without an explicit resource decision from
  the user.
- Keep BLAS/OpenMP thread limits imposed by the launcher. Do not override them
  from an experiment.

Small source inspections and unit tests that do not load a full graph may run
directly. If uncertain, use the guarded launcher.
