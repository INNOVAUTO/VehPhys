import math
import pytest
from validation.interfaces06 import pose, cycle, advance


def test_local_origin_and_bumper():
    assert pose('CARLA', 4, 3, 90, 1) == pytest.approx((4, -4, -math.pi/2))
    assert pose('SUMO', 4, 3, 0, -2) == pytest.approx((4, 1, math.pi/2))
    assert pose('SUMO', 4, 3, 90, -2) == pytest.approx((2, 3, 0))
    with pytest.raises(ValueError):
        pose('SUMO', -2**30, 3, 180, -2)


def test_energy_cycle():
    assert cycle([(0, 0), (1, 4), (3, 4)]) == 10
    for invalid in ([(0, 1), (0, 2)], [(0, 1), (1, -1)], [(0, math.nan), (1, 1)]):
        with pytest.raises(ValueError):
            cycle(invalid)


def test_early_return():
    assert advance(1, 2, 1.25) == (1.25, .75)
    for invalid in (1, 2.1, math.nan):
        with pytest.raises(ValueError):
            advance(1, 2, invalid)
