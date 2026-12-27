"""Isolated PyChrono 9 reference. Run in a dedicated CPython 3.10 process."""
import ctypes
import json
import os
from pathlib import Path
import sys
import time


def engine():
    root = Path('.local_refs').resolve()
    dirs = [root / name / 'Library/bin' for name in
            ('chrono9', 'irr9', 'libjpeg9', 'sdl9', 'sdl29')]
    dirs.append(Path(sys.prefix) / 'Library/bin')
    handles = [os.add_dll_directory(str(d)) for d in dirs]
    os.environ['PATH'] = str(dirs[4]) + os.pathsep + os.environ['PATH']
    os.environ.update(OMP_NUM_THREADS='1', SDL_VIDEODRIVER='dummy', SDL_AUDIODRIVER='dummy')
    handles.append(ctypes.WinDLL(str(dirs[4] / 'SDL2.dll')))
    sys.path.insert(0, str(root / 'chrono9/Lib/site-packages'))
    import pychrono as c
    import pychrono.vehicle as v
    v.SetDataPath(c.GetChronoDataPath() + 'vehicle/')
    return c, v, handles


def drive(c, v, soil, dt, grid=0.05, static=False, *, disconnect=False, brake=0., nsc=False,
          patch_mass=None):
    if static and soil:
        raise ValueError("settling measurement requires a rigid patch")
    if nsc and soil:
        raise ValueError("NSC comparison restricted to the rigid patch")
    truck = v.HMMWV_Full()
    truck.SetContactMethod(c.ChContactMethod_NSC if nsc else c.ChContactMethod_SMC)
    truck.SetInitPosition(c.ChCoordsysd(c.ChVector3d(-3, 0, 0.6), c.ChQuaterniond(1, 0, 0, 0)))
    truck.SetEngineType(v.EngineModelType_SHAFTS)
    truck.SetTransmissionType(v.TransmissionModelType_AUTOMATIC_SHAFTS)
    truck.SetDriveType(v.DrivelineTypeWV_AWD)
    truck.SetTireType(v.TireModelType_RIGID)
    truck.Initialize()
    system = truck.GetSystem()
    system.SetCollisionSystemType(c.ChCollisionSystem.Type_BULLET)
    if soil:
        ground = v.SCMTerrain(system)
        ground.SetSoilParameters(2e6, 0, 1.1, 0, 30, 0.01, 2e8, 3e4)
        ground.Initialize(16, 6, grid)
    else:
        ground = v.RigidTerrain(system)
        mat = c.ChContactMaterialNSC() if nsc else c.ChContactMaterialSMC()
        mat.SetFriction(0.8)
        patch = ground.AddPatch(mat, c.CSYSNORM, 16, 6)
        ground.Initialize()
        if patch_mass is not None:
            assert patch.GetGroundBody().IsFixed()
            patch.GetGroundBody().SetMass(patch_mass)
    car = truck.GetVehicle()
    if disconnect:
        car.DisconnectDriveline()
    u = v.DriverInputs()
    u.m_braking = brake
    rows = []
    loads = []
    if static:
        bodies = [b for b in system.GetBodies() if not b.IsFixed()]
        def momentum():
            return sum(b.GetMass() * b.GetPosDt().z for b in bodies)
        print('body mass vs vehicle mass', sum(b.GetMass() for b in bodies), car.GetMass(), flush=True)
    start = time.perf_counter()
    count = round((6 if static else 2) / dt)
    for i in range(count + 1):
        t = i * dt
        u.m_throttle = 0. if static else max(0., min(.6, (t - .5) * 3))
        if static and i == count * .75:
            initial_p = momentum()
        if static and i > count * .75:
            system.GetContactContainer().ComputeContactForces()
            loads.append(-patch.GetGroundBody().GetContactForce().z)
        if i % round(.05 / dt) == 0:
            pos = car.GetPos()
            rows.append([system.GetChTime(), u.m_throttle, pos.x, pos.y, pos.z, car.GetSpeed()])
        if i == count:
            break
        ground.Synchronize(t)
        truck.Synchronize(t, u, ground)
        ground.Advance(dt)
        truck.Advance(dt)
    cost = time.perf_counter() - start
    if static:
        weight = -car.GetMass() * system.GetGravitationalAcceleration().z
        avg_load = sum(loads)/len(loads)
        return dict(dt=dt, weight_N=weight, mean_load_N=sum(loads)/len(loads),
                    disconnect=disconnect, brake=brake, method='NSC' if nsc else 'SMC',
                    patch_mass=patch.GetGroundBody().GetMass(),
                    load_std_N=(sum((f-avg_load)**2 for f in loads)/len(loads))**.5,
                    body_weight_N=-sum(b.GetMass() for b in bodies)*system.GetGravitationalAcceleration().z,
                    momentum_rate_N=(momentum()-initial_p)/(len(loads)*dt),
                    samples=rows, wall_s=cost)
    # Sample the final surface on the same physical lattice across runs.
    profile = [[i / 20, min(ground.GetHeight(c.ChVector3d(i / 20, j / 20, 0))
                            for j in range(-30, 31))] for i in range(-110, 111)]
    return dict(surface='SCM' if soil else 'rigid', dt=dt, grid=grid if soil else None,
                wall_s=cost, samples=rows, min_height_by_x_m=profile)


if __name__ == '__main__':
    c, v, handles = engine()
    if '--rigid' in sys.argv:
        settling = drive(c, v, False, .00025, static=True)
        print(settling['weight_N'], settling['mean_load_N'], flush=True)
        refined = [drive(c, v, False, d) for d in (.00025, .000125)]
        print([x['samples'][-1] for x in refined])
        Path('reports/chrono_rigid.json').write_text(json.dumps(
            dict(settling=settling, runs=refined), allow_nan=False, indent=1), encoding='utf8')
        sys.exit()
    runs = []
    for soil, dt, grid in [(False, .001, None), (True, .001, .05),
                           (False, .0005, None), (True, .0005, .05), (True, .0005, .025)]:
        result = drive(c, v, soil, dt, grid)
        print(soil, dt, grid, result['samples'][-1], min(z for _, z in result['min_height_by_x_m']),
              result['wall_s'], flush=True)
        runs.append(result)
    Path('reports/chrono06.json').write_text(json.dumps(
        dict(engine='PyChrono 9.0.0 py310_4852', columns=['time_s', 'throttle', 'x_m',
             'y_m', 'z_m', 'speed_mps'], runs=runs), allow_nan=False, indent=1), encoding='utf8')
