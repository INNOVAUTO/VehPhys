"""Regression tests for host defaults and explicit CPU thread requests."""
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from validation.cpu_check import configure_threads


@pytest.mark.parametrize("initial,actual", [(2, 4), (4, 4), (2, 2)])
def test_requested_cpu_threads(initial, actual):
    backend = SimpleNamespace(
        __version__="test",
        get_num_threads=Mock(side_effect=[initial, actual]),
        set_num_threads=Mock(),
    )
    if actual == 4:
        configure_threads(backend, 4)
    else:
        with pytest.raises(RuntimeError, match="Requested 4 CPU threads, but PyTorch configured 2"):
            configure_threads(backend, 4)
    if initial != 4:
        backend.set_num_threads.assert_called_once_with(4)
    else:
        backend.set_num_threads.assert_not_called()
