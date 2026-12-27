"""Independent vertical test fixtures. Execute only in the PyChrono process."""
import math
import statistics
from validation.chrono06 import engine, json, Path

R, B, M = .467, .254, 2573.138/4
K, N = 2e6, 1.1


def setup(c, sphere=False):
    s = c.ChSystemSMC()
    s.SetGravitationalAcceleration(c.ChVector3d(0,0,-9.81))
    s.SetCollisionSystemType(c.ChCollisionSystem.Type_BULLET)
    mat = c.ChContactMaterialSMC()
    mat.SetFriction(.9)
    mat.SetRestitution(.1)
    mat.SetYoungModulus(2e7)
    mat.SetPoissonRatio(.3)
    if sphere:
        b = c.ChBodyEasySphere(R, M/(4*math.pi*R**3/3), False, True, mat)
    else:
        b = c.ChBodyEasyCylinder(c.ChAxis_Y, R, B, M/(math.pi*R**2*B), False, True, mat)
    b.SetPos(c.ChVector3d(0, 0, R+.01))
    s.Add(b)
    return s, b


def static(c, v, sphere, hooke, modulus, mass=None):
    s, b = setup(c, sphere)
    s.SetContactForceModel(c.ChSystemSMC.Hooke if hooke else c.ChSystemSMC.Hertz)
    g = v.RigidTerrain(s)
    mat = c.ChContactMaterialSMC()
    mat.SetFriction(.8)
    mat.SetYoungModulus(modulus)
    patch = g.AddPatch(mat, c.CSYSNORM, 4, 4)
    g.Initialize()
    if mass is not None:
        assert patch.GetGroundBody().IsFixed()
        patch.GetGroundBody().SetMass(mass)
    dt = .00025
    f, speed = [], []
    for i in range(24000):
        g.Synchronize(i*dt)
        g.Advance(dt)
        s.DoStepDynamics(dt)
        if i >= 18000:
            s.GetContactContainer().ComputeContactForces()
            f.append(-patch.GetGroundBody().GetContactForce().z)
            speed.append(b.GetPosDt().Length())
    weight = -b.GetMass()*s.GetGravitationalAcceleration().z
    return dict(shape='sphere' if sphere else 'cylinder', weight_N=weight,
                law='Hooke' if hooke else 'Hertz', ground_E=modulus,
                patch_mass=patch.GetGroundBody().GetMass(),
                mean_N=statistics.mean(f), std_N=statistics.pstdev(f),
                bias=abs(statistics.mean(f)/weight-1), peak_speed=max(speed))


def press(c, v, spacing):
    s, b = setup(c)
    s.SetGravitationalAcceleration(c.ChVector3d(0,0,0))
    g = v.SCMTerrain(s, False)
    g.SetSoilParameters(K, 0, N, 0, 30, .01, 2e8, 0)
    g.SetCosimulationMode(True)
    g.Initialize(1.2, .8, spacing)
    rows = []
    for i in range(26):
        z = (i-5)*.002
        b.SetPos(c.ChVector3d(0,0,R-z))
        g.Synchronize(i*.001)
        g.Advance(.001)
        s.DoStepDynamics(.001)
        force = c.ChVector3d()
        g.GetContactForceBody(b, force, c.ChVector3d())
        depth = -g.GetHeight(c.ChVector3d(0,0,0))
        rows.append([z, depth, force.z])
    return dict(spacing=spacing, samples=rows)


if __name__ == '__main__':
    c, v, handles = engine()
    rigs = [static(c,v,flag,law,E) for E in (2e5,2e7) for law in (False, True) for flag in (True, False)]
    rigs.extend(static(c,v,flag,False,E,38400.) for E in (2e5,2e7) for flag in (True,False))
    grids = [press(c,v,dx) for dx in (.02,.01,.005)]
    print(rigs)
    print([a['samples'][-1] for a in grids])
    Path('reports/rig06.json').write_text(json.dumps(dict(
        radius=R,width=B,mass=M,kphi=K,n=N,static=rigs,grids=grids,
        columns=['command_m','center_m','force_N']),allow_nan=False,indent=1),encoding='utf8')
