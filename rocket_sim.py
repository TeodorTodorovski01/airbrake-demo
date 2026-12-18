"""Rocket + airbrake flight model, 2-D (x = downrange, z = altitude AGL), from ignition to apogee.

Edit the constants below to match your rocket (OpenRocket gives mass, diameter and Cd).
"""
import math
from bisect import bisect_right
from functools import lru_cache

import numpy as np

# ---------- Rocket (defaults: 102 mm airframe on a Cesaroni M1670) ----------
DIAM = 0.1024                    # m
AREA = math.pi * DIAM**2 / 4
DRY_MASS = 14.78                 # kg without motor and without plates + cam (added per material)
# Cesaroni 6026M1670-P certification thrust curve (thrustcurve.org)
MOTOR_T = [0, 0.055, 0.092, 0.1, 0.15, 0.2, 0.5, 1, 1.5, 2, 2.5, 2.9, 3, 3.3, 3.4, 3.9]
MOTOR_F = [0, 100, 1500, 2000, 2200, 1800, 1950, 2034, 2000, 1900, 1760, 1700, 1650, 530, 350, 0]
MOTOR_TOTAL, MOTOR_PROP = 5.231, 2.130   # kg
BURN = MOTOR_T[-1]
CD_M = [0.0, 0.5, 0.8, 0.9, 1.0, 1.1, 1.3, 2.0]      # Mach
CD_V = [0.45, 0.45, 0.48, 0.55, 0.70, 0.72, 0.65, 0.50]
CD_COAST_EXTRA = 0.08            # base drag once the motor stops

# ---------- Airbrakes (team CAD "MSRT Airbrake v2") ----------
# 3 curved flaps (ring sectors, ~90 deg of arc) lie flat in the airframe and slide straight out through
# slots in the tube wall. A cam plate with 3 spiral slots, turned by the servo, pushes them via pins.
# Travel is linear in cam angle, so brake % = servo % = travel %.
BRAKE_PLATES = 3
BRAKE_ARC = math.radians(90)     # arc each flap covers
BRAKE_MAX_EXT = 0.020            # m, how far each flap sticks out of the body at 100 % (from the CAD)
BRAKE_CD = 1.2                   # flat plate across the flow
BRAKE_SERVO_DEG = 100.0          # cam rotation from closed to fully out (from the CAD)
BRAKE_TRAVEL_S = 0.4             # s, closed -> fully out
BRAKE_PLATE_WIDTH = DIAM / 2 * BRAKE_ARC   # m, flap width where it leaves the tube (arc length)


def flap_area(brake):
    """Exposed area of one flap (ring sector between the tube wall and the flap edge), m2."""
    r = DIAM / 2
    return BRAKE_ARC / 2 * ((r + brake * BRAKE_MAX_EXT) ** 2 - r * r)


BRAKE_AREA = BRAKE_PLATES * flap_area(1.0)
PLATE_LEN = 2 * BRAKE_MAX_EXT    # m, half of each plate always stays inside its guide
CAM_VOL = 30e-6                  # m3 of material in the spiral cam (housing is fixed, inside DRY_MASS)
STRESS_KT = 2.0                  # stress concentration where the plate leaves the body wall

# Material of the plates + spiral cam: changes mass (speed, acceleration, altitude) and plate strength.
# Stability is assumed unchanged. strength = usable bending strength in MPa (3D prints: across layers).
MATERIALS = {
    "Aluminium 6061-T6": dict(rho=2700, strength=240, t=2.0, note="machined, strong, mid weight"),
    "PLA (3D printed)": dict(rho=1240, strength=25, t=2.5, note="light and cheap, weak across print layers"),
    "Carbon fibre plate": dict(rho=1550, strength=450, t=1.5, note="light and very strong, expensive"),
    "Steel S235 sheet": dict(rho=7850, strength=235, t=1.0, note="heavy thin sheet"),
    "PLA thin (1 mm)": dict(rho=1240, strength=25, t=1.0, note="printed thin to save weight, breaks at high speed"),
}
DEFAULT_MATERIAL = "Aluminium 6061-T6"


def plate_mass(material):
    m = MATERIALS[material]
    return m["rho"] * BRAKE_PLATES * BRAKE_PLATE_WIDTH * PLATE_LEN * m["t"] / 1000


def module_mass(material):
    return MATERIALS[material]["rho"] * CAM_VOL + plate_mass(material)


def plate_stress(q, brake, material):
    """Bending stress (MPa) at the flap root. The part sticking out (ext) carries F = q*Cd*area and is a
    cantilever from the tube wall: M = F*ext/2, sigma = 6M/(w t^2), w = flap width at the wall."""
    ext, t = brake * BRAKE_MAX_EXT, MATERIALS[material]["t"] / 1000
    M = q * BRAKE_CD * flap_area(brake) * ext / 2
    return STRESS_KT * 6 * M / (BRAKE_PLATE_WIDTH * t**2) / 1e6


# ---------- Mission / site ----------
TARGET_APOGEE = 3048.0           # m above the pad
ELEV, T_GROUND = 1401.0, 303.15  # Spaceport America, 30 C
WIND = 4.0                       # m/s at 10 m AGL, blowing downrange
RAIL_LEN, RAIL_TILT = 5.18, 4.0  # m, deg from vertical
G = 9.80665 * (6371000 / (6371000 + ELEV)) ** 2
P_GROUND = 101325.0 * (T_GROUND / (T_GROUND + 0.0065 * ELEV)) ** 5.25588
RX, RZ = math.sin(math.radians(RAIL_TILT)), math.cos(math.radians(RAIL_TILT))

_tg = np.arange(0, BURN + 5e-4, 1e-3)
_fg = np.interp(_tg, MOTOR_T, MOTOR_F)
_ig = np.concatenate([[0], np.cumsum((_fg[1:] + _fg[:-1]) / 2e3)])
I_TOTAL = float(_ig[-1])


_F = _fg.tolist()
_M = (DRY_MASS + MOTOR_TOTAL - MOTOR_PROP * _ig / I_TOTAL).tolist()   # mass on a 1 ms grid


def thrust(t):
    return _F[int(t * 1e3)] if 0 <= t < BURN else 0.0


def mass(t):
    return _M[min(int(t * 1e3), len(_M) - 1)] if t > 0 else _M[0]


def air_density(z):
    T = T_GROUND - 0.0065 * z
    return P_GROUND * (T / T_GROUND) ** 5.25588 / (287.05 * T)


def _cd(mach):
    i = min(max(bisect_right(CD_M, mach), 1), len(CD_M) - 1)
    f = min((mach - CD_M[i - 1]) / (CD_M[i] - CD_M[i - 1]), 1.0)
    return CD_V[i - 1] + f * (CD_V[i] - CD_V[i - 1])


def _step(st, brake, dt, extra=0.0):
    """One Euler step. st = (t, x, z, vx, vz, dx, dz); (dx, dz) = nose direction; extra = added mass, kg."""
    t, x, z, vx, vz, dx, dz = st
    T = T_GROUND - 0.0065 * z
    rho = P_GROUND * (T / T_GROUND) ** 5.25588 / (287.05 * T)
    mach_a = math.sqrt(401.87 * T)
    rx, rz = vx - WIND * (max(z, 0.5) / 10) ** (1 / 7), vz
    V = math.hypot(rx, rz)
    F, m = thrust(t), mass(t) + extra
    on_rail = x * RX + z * RZ < RAIL_LEN and t < BURN
    if not on_rail and V > 1:   # weathercock: nose turns into the airflow, 0.2 s lag
        k = dt / 0.2
        dx, dz = dx + (rx / V - dx) * k, dz + (rz / V - dz) * k
        n = math.hypot(dx, dz)
        dx, dz = dx / n, dz / n
    cd = _cd(V / mach_a) + (0.0 if F > 0 else CD_COAST_EXTRA)
    q = 0.5 * rho * V * V
    D = q * (cd * AREA + BRAKE_CD * BRAKE_PLATES * flap_area(brake))
    ux, uz = (rx / V, rz / V) if V > 1e-6 else (0.0, 0.0)
    ax, az = (F * dx - D * ux) / m, (F * dz - D * uz) / m - G
    if on_rail:
        along = max(ax * RX + az * RZ, 0.0)
        ax, az = along * RX, along * RZ
    vx, vz = vx + ax * dt, vz + az * dt
    g_load = math.hypot(ax, az + G) / 9.80665       # what an accelerometer reads
    return (t + dt, x + vx * dt, z + vz * dt, vx, vz, dx, dz), V / mach_a, g_load, q


def apogee_from(st, brake, extra=0.0, dt=0.02):
    """Apogee if the brakes stay at `brake` from state st on."""
    while st[0] <= BURN or st[4] > 0:
        st = _step(st, brake, dt, extra)[0]
    return st[2]


AUTO_PERIOD = 0.25      # s, autopilot update period
AUTO_STRESS_MARGIN = 0.8  # autopilot never loads the flaps past 80 % of the material strength


def autopilot(st, q, material, extra):
    """Flight computer: smallest opening whose predicted apogee is the target, capped so the flaps
    stay below AUTO_STRESS_MARGIN of their strength at the current dynamic pressure q."""
    limit = AUTO_STRESS_MARGIN * MATERIALS[material]["strength"]
    lo, cap = 0.0, 1.0
    if plate_stress(q, 1.0, material) > limit:
        hi = 1.0
        for _ in range(12):
            lo, hi = (lo, (lo + hi) / 2) if plate_stress(q, (lo + hi) / 2, material) > limit else ((lo + hi) / 2, hi)
        cap = lo
    if apogee_from(st, 0.0, extra, 0.05) <= TARGET_APOGEE:
        return 0.0
    lo, hi = 0.0, cap
    for _ in range(7):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if apogee_from(st, mid, extra, 0.05) > TARGET_APOGEE else (lo, mid)
    return hi


@lru_cache(maxsize=64)
def simulate(deploy_alt=None, amount=0.0, material=DEFAULT_MATERIAL, auto=False, dt=0.005, frame_dt=0.05):
    """Fly to apogee. Brakes open to `amount` (0..1) once above deploy_alt, only after burnout.
    If the plate stress passes the material strength, the plates tear off: no more brake drag and
    a lighter rocket, so it climbs higher than planned (the show also draws it going unstable).
    auto=True: the flight computer ignores deploy_alt/amount and flies the brakes itself (autopilot()).

    Returns lists sampled every frame_dt: t, x, z, v, mach, g, brake, stress (MPa), pred (predicted
    apogee), plus apogee, apogee_t, deploy_t, burnout_alt, material, module_mass, fail (None or dict).
    """
    st = (0.0, 0.0, 0.0, 0.0, 0.0, RX, RZ)
    brake, deploy_t, burnout_alt, fail = 0.0, None, None, None
    extra, strength = module_mass(material), MATERIALS[material]["strength"]
    out = {k: [] for k in ("t", "x", "z", "v", "mach", "g", "brake", "stress", "pred")}
    k, last_pred_brake, q, next_ctl, auto_cmd = 0, None, 0.0, 0.0, 0.0
    while True:
        t, z = st[0], st[2]
        if burnout_alt is None and t >= BURN:
            burnout_alt = z
        cmd = amount if deploy_alt is not None and t > BURN and z >= deploy_alt and not fail else 0.0
        if auto and t > BURN and not fail:
            if t >= next_ctl:                           # flight computer re-plans at 4 Hz
                auto_cmd, next_ctl = autopilot(st, q, material, extra), t + AUTO_PERIOD
            cmd = auto_cmd
        if cmd > 0 and deploy_t is None:
            deploy_t = t
        brake += max(-dt / BRAKE_TRAVEL_S, min(dt / BRAKE_TRAVEL_S, cmd - brake))
        nxt, mach, g, q = _step(st, brake, dt, extra)
        stress = plate_stress(q, brake, material)
        if fail is None and stress > strength:          # plates tear off
            fail = dict(t=round(t, 3), alt=round(z, 1), speed=round(math.hypot(st[3], st[4]), 1),
                        q_kpa=round(q / 1000, 1), stress=round(stress, 1), strength=strength)
            brake, extra = 0.0, extra - plate_mass(material)
        done = t > BURN and nxt[4] <= 0
        if t >= k * frame_dt - 1e-9 or done:
            k += 1
            out["t"].append(round(t, 3))
            out["x"].append(round(st[1], 2))
            out["z"].append(round(z, 2))
            out["v"].append(round(math.hypot(st[3], st[4]), 2))
            out["mach"].append(round(mach, 3))
            out["g"].append(round(g, 2))
            out["brake"].append(round(brake, 3))
            out["stress"].append(round(stress, 1))
            if k % 5 == 1 or brake != last_pred_brake:   # re-predict every 0.25 s or when brakes move
                pred, last_pred_brake = round(apogee_from(st, brake, extra), 1), brake
            out["pred"].append(pred)
        st = nxt
        if done:
            break
    out.update(apogee=round(st[2], 1), apogee_t=round(st[0], 2), deploy_t=deploy_t,
               burnout_alt=round(burnout_alt, 1), material=material,
               module_mass=round(module_mass(material), 3), fail=fail)
    return out
