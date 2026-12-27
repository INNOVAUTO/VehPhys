"""Optional Windows regression using a specific Conda Intel OpenMP build."""
import argparse
import ctypes
import hashlib
import os
from pathlib import Path
import sys

# intel-openmp 2025.0.0 haa95532_1164, win-64. No DLL is distributed.
SHA256 = "3e69ef3e52deff22ba0e44c36e1198dcae1657098e63a2d550842b717eb59175"


def load_runtime(threads):
    """Use only in a fresh process, before importing numerical packages."""
    if sys.platform != "win32" or threads < 1:
        raise RuntimeError("Windows and a positive CPU thread count are required")
    path = Path(sys.prefix) / "Library" / "bin" / "libiomp5md.dll"
    if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != SHA256:
        raise RuntimeError("Expected Conda intel-openmp 2025.0.0 haa95532_1164 in this environment")
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    lookup = kernel.GetModuleHandleW
    lookup.argtypes = [ctypes.c_wchar_p]
    lookup.restype = ctypes.c_void_p
    if lookup(path.name) or "torch" in sys.modules:
        raise RuntimeError("Start a fresh Python process without a loaded OpenMP runtime")
    os.environ["OMP_NUM_THREADS"] = os.environ["MKL_NUM_THREADS"] = str(threads)
    runtime = ctypes.WinDLL(str(path))
    if lookup(path.name) != runtime._handle:
        raise RuntimeError("Unexpected OpenMP module")
    return runtime


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--threads", type=int, required=True)
    args = parser.parse_args()
    runtime = load_runtime(args.threads)
    import torch
    import pytest
    print("PyTorch", torch.__version__, "Intel OpenMP 2025.0.0", torch.get_num_threads(), flush=True)
    assert torch.get_num_threads() == runtime.omp_get_max_threads() == args.threads
    x = torch.full((129, 257), .85, dtype=torch.double)
    assert (x == .85).all()
    from vehphys.terrain_ext import test_road as road
    grid = road(x, "plane", slope=.08, bank=-.04)
    assert torch.isfinite(grid.height).all()
    raise SystemExit(pytest.main(["-q", "-rs", "-s", "-p", "no:cacheprovider"]))


if __name__ == "__main__":
    main()
