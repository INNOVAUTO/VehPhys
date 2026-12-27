"""Explicit boundary checks only. No server connection or external stepping."""
from importlib.util import find_spec
import json
import math
from pathlib import Path
import platform
import shutil

MODULES = dict(FASTSim='fastsim', CARLA='carla', SUMO='traci', MuJoCo='mujoco',
               FMI='fmpy', ROS2='rclpy')


def pose(source, x, y, degrees, to_cg_m):
    """Map co-located local roads to +x forward, +y left, CCW; offset along heading."""
    if not all(map(math.isfinite, (x, y, degrees, to_cg_m))):
        raise ValueError('non-finite pose')
    if source == 'CARLA':
        y, yaw = -y, -math.radians(degrees)
    elif source == 'SUMO':
        if -2**30 in (x, y, degrees) or not 0 <= degrees <= 360 or to_cg_m > 0:
            raise ValueError('invalid SUMO pose or bumper offset')
        yaw = math.radians(90-degrees)
    else:
        raise ValueError(source)
    return x+to_cg_m*math.cos(yaw), y+to_cg_m*math.sin(yaw), math.remainder(yaw, 2*math.pi)


def cycle(rows):
    """Validate (time_s, forward_speed_mps) and integrate a linear speed trace."""
    if len(rows) < 2 or rows[0][0] != 0:
        raise ValueError('cycle must start at zero and include an interval')
    if any(not math.isfinite(t) or not math.isfinite(v) or v < 0 for t, v in rows):
        raise ValueError('forward cycle only')
    length = 0.
    for (t, v), (end, w) in zip(rows, rows[1:]):
        if end <= t:
            raise ValueError('time must increase')
        length += (end-t)*(v+w)/2
    return length


def advance(t, end, actual):
    """Strict local co-simulation clock after a successful communication step."""
    if not all(map(math.isfinite, (t, end, actual))) or not t < actual <= end:
        raise ValueError('non-advancing or overshooting clock')
    return actual, end-actual


if __name__ == '__main__':
    data = dict(python=platform.python_version(),
                modules={m: find_spec(m) is not None for m in [*MODULES.values(), 'libsumo']},
                executables={m: bool(shutil.which(m)) for m in ['sumo', 'ros2', 'CarlaUE4']},
                scope='discovery only, no imports, server calls or engine steps')
    print(data)
    Path('reports/interfaces06.json').write_text(json.dumps(data, indent=2), encoding='utf8')
