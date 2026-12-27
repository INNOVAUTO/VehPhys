"""Run the CPU regression suite in a fresh process and examine native diagnostics."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def run(threads, conda_openmp=False):
    env = dict(os.environ, OMP_NUM_THREADS=str(threads), MKL_NUM_THREADS=str(threads),
               PYTHONDONTWRITEBYTECODE="1", PYTHONFAULTHANDLER="1")
    # Enable diagnostics before importing torch. Keep pytest capture disabled.
    commands = [
        ["-c", """import torch, sys
n = int(sys.argv[1])
print('PyTorch', torch.__version__, 'CPU threads', torch.get_num_threads(), flush=True)
assert torch.get_num_threads() == n
x = torch.full((129, 257), 0.85, dtype=torch.float64)
assert (x == 0.85).all()
from vehphys.terrain_ext import test_road
road = test_road(x, 'plane', slope=0.08, bank=-0.04)
assert torch.isfinite(road.height).all()
""", str(threads)],
        ["-m", "pytest", "-q", "-rs", "-s", "-p", "no:cacheprovider"],
    ]
    if threads == 1:
        commands.insert(1, ['-m', 'validation.parallel_cpu'])
    if conda_openmp:
        commands = [['-m', 'validation.windows_openmp', '--threads', str(threads)]]
    for args in commands:
        result = subprocess.run([sys.executable, "-X", "faulthandler", *args], env=env,
                                cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        log = result.stdout
        sys.stdout.buffer.write(log)
        sys.stdout.buffer.flush()
        if result.returncode or any(s in log.lower() for s in
                (b"windows fatal exception", b"fatal python error", b"access violation", b"omp: error")):
            raise SystemExit(f"Regression failed at {threads} CPU threads (exit {result.returncode}).")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--threads", type=int, nargs="+", default=[1] if sys.platform == "win32" else [1, 4])
    parser.add_argument('--conda-openmp', action='store_true', help='Test the pinned Windows runtime')
    options = parser.parse_args()
    counts = options.threads
    if min(counts) < 1:
        parser.error("thread counts must be positive")
    for count in counts:
        run(count, options.conda_openmp)
