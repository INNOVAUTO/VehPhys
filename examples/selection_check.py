"""Reproduce the design note's synthetic single-track checks. Python 3, stdlib only.

No fitted vehicle, simulator benchmark or road-test claim. Constant positive
body-x speed U, small angles, linear axle stiffness in N/rad, SI elsewhere.
"""
from math import atan, isclose, tan

M, IZ = 1500.0, 2500.0
A, B = 1.2, 1.6
CF, CR = 80000.0, 80000.0
L = A + B
DELTA = 0.04
G = 9.81


def rhs(x, speed, delta):
    vy, r = x
    fyf = CF * (delta - (vy + A*r)/speed)
    fyr = -CR * (vy - B*r)/speed
    return (fyf + fyr)/M - speed*r, (A*fyf - B*fyr)/IZ


def simulate(speed, delta, dt, n):
    def shift(x, direction, t):
        return tuple(a + t*b for a, b in zip(x, direction))

    x = (0.0, 0.0)
    for _ in range(n):
        k1 = rhs(x, speed, delta)
        k2 = rhs(shift(x, k1, dt/2), speed, delta)
        k3 = rhs(shift(x, k2, dt/2), speed, delta)
        k4 = rhs(shift(x, k3, dt), speed, delta)
        x = tuple(z + dt*(p + 2*q + 2*s + t)/6
                  for z, p, q, s, t in zip(x, k1, k2, k3, k4))
    return x


def spectral_radius(speed, dt):
    # Linear system columns A e_i and exact RK4 stability polynomial.
    a, c = rhs((1.0, 0.0), speed, 0.0)
    b, d = rhs((0.0, 1.0), speed, 0.0)
    disc = complex((a-d)**2 + 4*b*c)**0.5
    z = [dt*(a + d + sign*disc)/2 for sign in (-1, 1)]
    return max(abs(1 + u + u**2/2 + u**3/6 + u**4/24) for u in z)


def main():
    k = M/L * (B/CF - A/CR)
    print("U  r_kin  r_linear  kin_excess_pct  ay_kin  ay_linear  dr_ddelta")
    for speed in (5., 15., 25.):
        r_kin = speed*tan(DELTA)/L
        gain = speed/(L + k*speed**2)
        expected = gain*DELTA
        r = simulate(speed, DELTA, 0.01, 1000)[1]
        h = 1e-6
        symmetric = (simulate(speed, DELTA+h, 0.01, 1000)[1]
                     - simulate(speed, DELTA-h, 0.01, 1000)[1])/(2*h)
        assert isclose(r, expected, rel_tol=1e-9)
        assert isclose(symmetric, gain, rel_tol=1e-8)
        print(f"{speed:2.0f} {r_kin:.6f} {r:.6f} {100*(r_kin/r-1):6.2f} "
              f"{speed*r_kin:.4f} {speed*r:.4f} {symmetric:.6f}")

    for dt in (0.020, 0.005):
        rho = spectral_radius(0.5, dt)
        print(f"U=0.5 dt={dt} RK4 spectral radius={rho:.6f}")
        assert (rho > 1) == (dt == 0.020)

    # Uniform friction, flat surface, no aero or combined longitudinal demand.
    mu, speed = 0.5, 25.0
    print(f"mu*g={mu*G:.4f}, kinematic rear-path screening angle="
          f"{atan(mu*G*L/speed**2):.6f} rad")
    # Rigid point transform, rear to CoM and back, no rear lateral slip.
    r = speed*tan(DELTA)/L
    vy_center = B*r
    assert isclose(vy_center - B*r, 0.0, abs_tol=1e-12)
    print(f"v_y at CoM={vy_center:.6f} m/s when rear lateral speed is zero")


if __name__ == "__main__":
    main()
