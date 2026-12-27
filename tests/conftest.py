"""Use one CPU thread for small deterministic Windows regression cases."""
import os
import sys


def pytest_sessionstart(session):
    if sys.platform == "win32" and "OMP_NUM_THREADS" not in os.environ:
        import torch
        torch.set_num_threads(1)
