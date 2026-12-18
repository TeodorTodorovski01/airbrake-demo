#!/usr/bin/env python3
"""Synthetic 3 km high-power rocket flight: truth trajectory + realistic sensor logs (CSV).

Physics: 3-DOF point mass, ISA atmosphere (hot-day offset), Mach-dependent Cd, wind power law,
rail, instant weathercocking (zero angle of attack), drogue at apogee, main at 1000 ft AGL.
Sensors: ICM-42688-like IMU, ADXL375 high-g, LIS3MDL mag, MS5611 baro, u-blox M9N GPS, 2S battery.
Run: python3 sim_flight.py   -> writes ./data/*.csv  (numpy + scipy)
"""
import csv, math, os
import numpy as np
from scipy.spatial.transform import Rotation

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
SEED = 42
# Site: Spaceport America, NM (Spaceport America Cup 10k ft launch site)
LAT0, LON0, ELEV = 32.9903, -106.9750, 1401.0
T_GROUND = 303.15            # K, 30 C June afternoon
WIND10 = 5.0                 # m/s at 10 m AGL, blowing toward +East (wind from west)
RAIL_LEN, RAIL_ELEV, RAIL_AZ = 5.18, 84.0, 90.0   # 17 ft rail, 6 deg off vertical toward East
TARGET_APOGEE = 3000.0       # m AGL; dry mass is solved to hit this
DIAM = 0.1024                # m, 4 in airframe
AREA = math.pi * DIAM**2 / 4
# Cesaroni 6026M1670-P, certification samples from thrustcurve.org
MOTOR_T = [0, 0.055, 0.092, 0.1, 0.15, 0.2, 0.5, 1, 1.5, 2, 2.5, 2.9, 3, 3.3, 3.4, 3.9]
MOTOR_F = [0, 100, 1500, 2000, 2200, 1800, 1950, 2034, 2000, 1900, 1760, 1700, 1650, 530, 350, 0]
MOTOR_TOTAL, MOTOR_PROP = 5.231, 2.130   # kg
BURN_END = MOTOR_T[-1]
# Typical 4 in min-ish drag curve (power-on); +0.08 base drag when motor is off
CD_M = [0.0, 0.5, 0.8, 0.9, 1.0, 1.1, 1.3, 2.0]
CD_V = [0.45, 0.45, 0.48, 0.55, 0.70, 0.72, 0.65, 0.50]
DROGUE_CDA = 1.5 * math.pi * 0.61**2 / 4   # 24 in drogue
MAIN_CDA = 1.5 * math.pi * 2.44**2 / 4     # 96 in main
MAIN_ALT = 305.0             # m AGL (1000 ft)
DROGUE_DELAY = 1.0           # s after true apogee (flight-computer detection lag)
DT = 0.001                   # integration step, s
T_PAD = 10.0                 # s of pad data before ignition
G0, RE = 9.80665, 6371000.0
P_GROUND = 101325.0 * (T_GROUND / (T_GROUND + 0.0065 * ELEV)) ** 5.25588
RATE_IMU, RATE_BARO, RATE_MAG, RATE_GPS = 200, 50, 50, 10  # Hz

_tg = np.arange(0, BURN_END + DT / 2, DT)
_fg = np.interp(_tg, MOTOR_T, MOTOR_F)
_ig = np.concatenate([[0], np.cumsum((_fg[1:] + _fg[:-1]) / 2 * DT)])
I_TOTAL = _ig[-1]
az, el = math.radians(RAIL_AZ), math.radians(RAIL_ELEV)
RAIL = np.array([math.cos(el) * math.sin(az), math.cos(el) * math.cos(az), math.sin(el)])  # ENU


def atmos(z):
    T = T_GROUND - 0.0065 * z
    p = P_GROUND * (T / T_GROUND) ** 5.25588
    return T, p, p / (287.05 * T), math.sqrt(401.87 * T)


def wind(z):
    return WIND10 * (max(z, 0.5) / 10) ** (1 / 7)


def simulate(dry, full=True):
    """Return apogee (full=False) or dict of per-step arrays + events."""
    pos, vel = np.zeros(3), np.zeros(3)
    phase, t = 0, -T_PAD       # 0 pad,1 boost,2 coast,3 drogue,4 main,5 landed
    ev, rec, d = {}, [], RAIL.copy()
    t_drogue = t_main = t_land = None
    vimp = 0.0
    while True:
        if phase == 0 and t >= 0:
            phase, ev["ignition"] = 1, t
        z = pos[2]
        T, p, rho, a_snd = atmos(z)
        g = G0 * (RE / (RE + ELEV + z)) ** 2
        vr = vel - np.array([wind(z), 0.0, 0.0])
        V = float(np.linalg.norm(vr))
        M = V / a_snd
        thrust = float(np.interp(t, MOTOR_T, MOTOR_F)) if 0 <= t <= BURN_END else 0.0
        m = dry + MOTOR_TOTAL - MOTOR_PROP * (float(np.interp(t, _tg, _ig)) / I_TOTAL if t > 0 else 0.0)
        on_rail = phase == 1 and pos @ RAIL < RAIL_LEN
        if phase in (1, 2) and not on_rail and V > 1:
            d = d + (vr / V - d) * DT / 0.2   # weathercock toward airspeed, 0.2 s time constant
            d = d / np.linalg.norm(d)
        cda = 0.0
        if t_drogue is not None:
            cda += DROGUE_CDA * min(1, (t - t_drogue) / 0.8)
        if t_main is not None:
            cda += MAIN_CDA * min(1, (t - t_main) / 1.5)
        q = 0.5 * rho * V * V
        cd = float(np.interp(M, CD_M, CD_V)) + (0.0 if thrust > 0 else 0.08)
        drag = -q * (cd * AREA + cda) * (vr / V if V > 1e-6 else 0)
        a = (thrust * d + drag) / m + np.array([0, 0, -g])
        if on_rail:
            a = max(float(a @ RAIL), 0.0) * RAIL
        if phase == 0:
            a = np.zeros(3)
        if phase == 5:          # ground impact: half-sine pulse, 60 ms
            a = np.zeros(3)
            if t - t_land < 0.06:
                a[2] = math.pi * vimp / 0.12 * math.sin(math.pi * (t - t_land) / 0.06)
        if full:
            rec.append((t, *pos, *vel, *a, M, q, m, thrust, phase, *d, g, T, p))
        if phase == 1 and "liftoff" not in ev and vel @ RAIL > 0:
            ev["liftoff"] = t
        if phase == 1 and "rail_exit" not in ev and not on_rail and pos @ RAIL >= RAIL_LEN:
            ev["rail_exit"] = t
        if phase < 5:
            vel = vel + a * DT
            pos = pos + vel * DT
        if phase == 1 and t > BURN_END:
            phase, ev["burnout"] = 2, t
        if phase == 2 and vel[2] <= 0 and "apogee" not in ev:
            ev["apogee"] = t
            if not full:
                return pos[2]
        if phase == 2 and "apogee" in ev and t >= ev["apogee"] + DROGUE_DELAY:
            phase, t_drogue = 3, t
            ev["drogue_deploy"] = t
        if phase == 3 and pos[2] <= MAIN_ALT:
            phase, t_main = 4, t
            ev["main_deploy"] = t
        if phase in (3, 4) and pos[2] <= 0:
            phase, t_land, vimp = 5, t, float(-vel[2])
            pos[2], vel = 0.0, np.zeros(3)
            ev["landing"] = t
        if phase == 5 and t > t_land + 10:
            break
        t += DT
    cols = "t e n u ve vn vu ae an au mach q mass thrust phase de dn du g temp p".split()
    arr = np.array(rec)
    return {c: arr[:, i] for i, c in enumerate(cols)}, ev


def solve_dry_mass():
    lo, hi = 3.0, 40.0           # heavier rocket -> lower apogee
    for _ in range(40):
        mid = (lo + hi) / 2
        if simulate(mid, full=False) > TARGET_APOGEE:
            lo = mid
        else:
            hi = mid
        if hi - lo < 1e-3:
            break
    return (lo + hi) / 2


def unit(v):
    return v / np.linalg.norm(v, axis=1, keepdims=True)


def attitude(tr, ev, idx, rng):
    """Body->ENU rotation matrices at sample indices. Body x = nose (roll axis)."""
    t = tr["t"][idx]
    asc = np.stack([tr["de"], tr["dn"], tr["du"]], 1)[idx]
    x = asc.copy()
    td, tl = ev["drogue_deploy"], ev["landing"]
    i_d = np.searchsorted(tr["t"], td)
    dir_dep = np.stack([tr["de"], tr["dn"], tr["du"]], 1)[i_d]
    desc = (t >= td) & (t < tl)
    if desc.any():               # swinging under chutes, slow yaw spin of the harness
        main = tr["phase"][idx] == 4
        amp = np.where(main, math.radians(12), math.radians(25))
        f = np.where(main, 0.25, 0.35)
        th = amp * np.sin(2 * np.pi * f * (t - td))
        ps = 0.4 * (t - td)
        pend = np.stack([np.sin(th) * np.cos(ps), np.sin(th) * np.sin(ps), np.cos(th)], 1)
        w = np.clip((t - td) / 1.0, 0, 1)[:, None]
        x[desc] = ((1 - w) * dir_dep + w * pend)[desc]
    land = t >= tl
    if land.any():               # tips over and lies on its side
        i_l = np.searchsorted(t, tl)
        x_last = x[max(i_l - 1, 0)]
        w = np.clip((t - tl) / 0.5, 0, 1)[:, None]
        x[land] = ((1 - w) * x_last + w * np.array([0.97, 0.2, 0.05]))[land]
    x = unit(x)
    # roll rate: fin-cant spin-up with airspeed, harness swivel under chute
    V = np.hypot(np.hypot(tr["ve"][idx] - [wind(z) for z in tr["u"][idx]], tr["vn"][idx]), tr["vu"][idx])
    ph = tr["phase"][idx]
    p = np.where(((ph == 1) | (ph == 2)) & (t >= ev["rail_exit"]), 0.02 * V, 0.0) + np.where((ph == 3) | (ph == 4), 0.6, 0.0)
    roll = np.cumsum(p) / RATE_IMU + rng.uniform(0, 2 * np.pi)
    y0 = unit(np.cross(x, [0, 1, 0]))
    z0 = np.cross(x, y0)
    c, s = np.cos(roll)[:, None], np.sin(roll)[:, None]
    y, z = c * y0 + s * z0, -s * y0 + c * z0
    return np.stack([x, y, z], 2)  # R[:, :, k] = body axis k in ENU


def gyro_from_R(R, dt):
    Rr = np.einsum("nji,njk->nik", R[:-1], R[1:])          # R_k^T R_{k+1}
    ang = np.arccos(np.clip((np.trace(Rr, axis1=1, axis2=2) - 1) / 2, -1, 1))
    k = np.where(ang > 1e-9, ang / np.sin(np.maximum(ang, 1e-9)), 1.0)
    v = 0.5 * np.stack([Rr[:, 2, 1] - Rr[:, 1, 2], Rr[:, 0, 2] - Rr[:, 2, 0], Rr[:, 1, 0] - Rr[:, 0, 1]], 1)
    w = v * k[:, None] / dt
    return np.vstack([w, w[-1:]])


def quat(R):
    return Rotation.from_matrix(R).as_quat(scalar_first=True)  # w, x, y, z


def quant(x, lsb):
    return np.round(x / lsb) * lsb


def gauss_markov(n, sigma, tau, dt, rng):
    a = math.exp(-dt / tau)
    e = np.zeros(n)
    e[0] = rng.normal(0, sigma)
    w = rng.normal(0, sigma * math.sqrt(1 - a * a), n)
    for i in range(1, n):
        e[i] = a * e[i - 1] + w[i]
    return e


def write(name, header, cols, fmt):
    with open(os.path.join(OUT, name), "w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(header)
        for row in zip(*cols):
            wr.writerow(["" if (isinstance(v, float) and math.isnan(v)) else f % v for v, f in zip(row, fmt)])


def main():
    rng = np.random.default_rng(SEED)
    os.makedirs(OUT, exist_ok=True)
    assert abs(I_TOTAL - 6041.7) < 80, I_TOTAL
    dry = solve_dry_mass()
    tr, ev = simulate(dry)
    N = len(tr["t"])
    gvec = np.stack([np.zeros(N), np.zeros(N), -tr["g"]], 1)
    f_w = np.stack([tr["ae"], tr["an"], tr["au"]], 1) - gvec     # specific force, ENU

    # ---------- IMU (200 Hz) ----------
    ii = np.arange(0, N, int(1 / (RATE_IMU * DT)))
    ti = tr["t"][ii]
    R = attitude(tr, ev, ii, rng)
    fb = np.einsum("nji,nj->ni", R, f_w[ii]) / G0                  # body specific force, g
    wb = np.degrees(gyro_from_R(R, 1 / RATE_IMU))                  # deg/s
    ph, thr, q = tr["phase"][ii], tr["thrust"][ii], tr["q"][ii]
    vib = np.where(thr > 0, 0.4, np.where(ph == 2, 0.1 * q / 50e3, np.where((ph == 3) | (ph == 4), 0.03, 0.005)))
    vib_g = rng.normal(0, 1, (len(ii), 3)) * vib[:, None]
    acc_lo = np.clip(quant((fb + vib_g) * (1 + rng.normal(0, 0.005, 3)) + rng.normal(0, 0.02, 3)
                           + rng.normal(0, 0.003, fb.shape), 16 / 32768), -16, 16)
    acc_hi = np.clip(quant(fb + vib_g + rng.normal(0, 0.4, 3) + rng.normal(0, 0.06, fb.shape), 0.049), -200, 200)
    gyr = np.clip(quant(wb + rng.normal(0, 0.3, 3) + rng.normal(0, 0.05, wb.shape)
                        + rng.normal(0, 1, wb.shape) * np.where(thr > 0, 1.0, 0.0)[:, None], 2000 / 32768), -2000, 2000)

    # ---------- Magnetometer (50 Hz) ----------
    # Approx. WMM field at Spaceport America: 47.5 uT, inclination 60 deg down, declination +7.5 deg
    F_, inc, dec = 47.5, math.radians(60.0), math.radians(7.5)
    B_w = F_ * np.array([math.cos(inc) * math.sin(dec), math.cos(inc) * math.cos(dec), -math.sin(inc)])
    mi = np.arange(0, len(ii), RATE_IMU // RATE_MAG)
    mag = quant(np.einsum("nji,j->ni", R[mi], B_w) + rng.normal(0, 5, 3) + rng.normal(0, 0.3, (len(mi), 3)), 0.0146)

    # ---------- Barometer MS5611 (50 Hz) ----------
    bi = np.arange(0, N, int(1 / (RATE_BARO * DT)))
    tb, Mb, qb = tr["t"][bi], tr["mach"][bi], tr["q"][bi]
    dp = -0.02 * qb - 0.10 * qb * np.exp(-((Mb - 0.97) / 0.06) ** 2)   # static-port + transonic dip
    for te in (ev["drogue_deploy"], ev["main_deploy"]):                # ejection-charge spike
        dp += np.where(tb >= te, 250 * np.exp(-np.maximum(tb - te, 0) / 0.15), 0)
    pres = quant(tr["p"][bi] + dp + rng.normal(0, 1, len(bi)) * (1.2 + 0.003 * qb), 1.0)
    tbay = np.empty(len(bi))
    tbay[0] = T_GROUND + 8                                             # sun-warmed av-bay
    for k in range(1, len(bi)):                                       # lags ambient, tau 90 s
        tbay[k] = tbay[k - 1] + (tr["temp"][bi[k]] + 3 - tbay[k - 1]) * (1 / RATE_BARO) / 90
    temp_c = quant(tbay - 273.15 + rng.normal(0, 0.02, len(bi)), 0.01)
    p_ref = pres[tb < -1].mean()
    alt_baro = 44330.77 * (1 - (pres / p_ref) ** 0.190263)               # standard-atmosphere formula

    # ---------- GPS u-blox M9N (10 Hz) ----------
    gi = np.arange(0, N, int(1 / (RATE_GPS * DT)))
    tg = tr["t"][gi]
    fmag = np.linalg.norm(f_w, axis=1) / G0
    hi_g_t = tr["t"][fmag > 4.0]                                       # airborne<4g dynamic model limit
    lost = np.array([((hi_g_t <= t) & (hi_g_t > t - 3.0)).any() for t in tg])
    eE, eN = gauss_markov(len(gi), 1.5, 60, 0.1, rng), gauss_markov(len(gi), 1.5, 60, 0.1, rng)
    eU = gauss_markov(len(gi), 3.0, 60, 0.1, rng)
    lat = LAT0 + np.degrees((tr["n"][gi] + eN) / RE)
    lon = LON0 + np.degrees((tr["e"][gi] + eE) / (RE * math.cos(math.radians(LAT0))))
    alt_msl = ELEV + tr["u"][gi] + eU
    vN, vE = tr["vn"][gi] + rng.normal(0, 0.05, len(gi)), tr["ve"][gi] + rng.normal(0, 0.05, len(gi))
    vD = -tr["vu"][gi] + rng.normal(0, 0.08, len(gi))
    sats = np.clip(16 + np.cumsum(rng.integers(-1, 2, len(gi))) // 20, 9, 22).astype(float)
    gps = [lat, lon, alt_msl, vN, vE, vD]
    for a in gps:
        a[lost] = np.nan
    sats[lost] = 0
    fix = np.where(lost, 0.0, 3.0)

    # ---------- Battery 2S LiPo (10 Hz) ----------
    batt = 8.15 - 0.0015 * (tg + T_PAD) + rng.normal(0, 0.01, len(gi))
    for te in (ev["drogue_deploy"], ev["main_deploy"]):                 # pyro fire sag
        batt -= np.where((tg >= te) & (tg < te + 0.3), 1.1, 0)
    batt = quant(batt, 0.01)

    # ---------- Self-checks: physics of specific force ----------
    pad = ti < -1
    assert abs(fb[pad, 0].mean() - math.sin(math.radians(RAIL_ELEV)) * tr["g"][0] / G0) < 1e-3, "pad must read +1 g"
    near_apo = np.abs(ti - ev["apogee"]) < 0.5
    assert np.abs(fb[near_apo]).max() < 0.1, "coast near apogee must read ~0 g"
    steady_main = (ph == 4) & (ti > ev["main_deploy"] + 8) & (ti < ev["landing"] - 1)
    assert abs(np.linalg.norm(fb[steady_main], axis=1).mean() - 1) < 0.05, "under main must read ~1 g"

    # ---------- Write CSVs ----------
    f4, f3, f6 = "%.4f", "%.3f", "%.6f"
    write("imu.csv", ["time_s", "acc_x_g", "acc_y_g", "acc_z_g", "gyro_x_dps", "gyro_y_dps", "gyro_z_dps",
                      "hg_acc_x_g", "hg_acc_y_g", "hg_acc_z_g"],
          [ti, *acc_lo.T, *gyr.T, *acc_hi.T], [f3] + [f6] * 3 + [f4] * 3 + ["%.3f"] * 3)
    write("mag.csv", ["time_s", "mag_x_uT", "mag_y_uT", "mag_z_uT"], [ti[mi], *mag.T], [f3] + [f4] * 3)
    write("baro.csv", ["time_s", "pressure_pa", "temp_c", "baro_alt_agl_m"], [tb, pres, temp_c, alt_baro],
          [f3, "%.0f", "%.2f", "%.2f"])
    write("gps.csv", ["time_s", "fix_type", "sats", "lat_deg", "lon_deg", "alt_msl_m", "vel_n_ms", "vel_e_ms",
                      "vel_d_ms"], [tg, fix, sats, *gps], [f3, "%.0f", "%.0f", "%.7f", "%.7f", "%.2f"] + ["%.2f"] * 3)
    write("power.csv", ["time_s", "batt_v"], [tg, batt], [f3, "%.2f"])
    qt = quat(R)
    write("truth.csv", ["time_s", "phase", "pos_e_m", "pos_n_m", "alt_agl_m", "vel_e_ms", "vel_n_ms", "vel_u_ms",
                        "speed_ms", "acc_e_ms2", "acc_n_ms2", "acc_u_ms2", "mach", "dyn_press_pa", "mass_kg",
                        "thrust_n", "air_temp_c", "air_press_pa", "q_w", "q_x", "q_y", "q_z"],
          [ti, ph, tr["e"][ii], tr["n"][ii], tr["u"][ii], tr["ve"][ii], tr["vn"][ii], tr["vu"][ii],
           np.linalg.norm(np.stack([tr["ve"], tr["vn"], tr["vu"]], 1)[ii], axis=1), tr["ae"][ii], tr["an"][ii],
           tr["au"][ii], tr["mach"][ii], q, tr["mass"][ii], thr, tr["temp"][ii] - 273.15, tr["p"][ii], *qt.T],
          [f3, "%.0f"] + [f3] * 10 + [f4, "%.1f", f4, "%.1f", "%.2f", "%.1f"] + [f6] * 4)

    # merged 200 Hz table: slow sensors blank between their samples
    nan = np.full(len(ii), np.nan)
    def spread(t_s, v):
        out = nan.copy()
        out[np.searchsorted(ti, t_s)] = v
        return out
    cols = [ti, *acc_lo.T, *gyr.T, *acc_hi.T, *[spread(ti[mi], c) for c in mag.T],
            spread(tb, pres), spread(tb, temp_c), spread(tb, alt_baro), spread(tg, fix), spread(tg, sats),
            *[spread(tg, c) for c in gps], spread(tg, batt)]
    write("all_sensors.csv", ["time_s", "acc_x_g", "acc_y_g", "acc_z_g", "gyro_x_dps", "gyro_y_dps", "gyro_z_dps",
                              "hg_acc_x_g", "hg_acc_y_g", "hg_acc_z_g", "mag_x_uT", "mag_y_uT", "mag_z_uT",
                              "pressure_pa", "temp_c", "baro_alt_agl_m", "gps_fix", "gps_sats", "lat_deg",
                              "lon_deg", "gps_alt_msl_m", "vel_n_ms", "vel_e_ms", "vel_d_ms", "batt_v"], cols,
          [f3] + [f6] * 3 + [f4] * 3 + [f3] * 3 + [f4] * 3 + ["%.0f", "%.2f", "%.2f", "%.0f", "%.0f", "%.7f",
                                                              "%.7f"] + ["%.2f"] * 5)

    # events
    T = tr["t"]
    spd = np.linalg.norm(np.stack([tr["ve"], tr["vn"], tr["vu"]], 1), axis=1)
    ev["max_velocity"] = T[np.argmax(spd)]
    boost = T < BURN_END + 0.5
    ev["max_accel"] = T[boost][np.argmax(np.linalg.norm(f_w[boost], axis=1))]
    rows = sorted(ev.items(), key=lambda kv: kv[1])
    with open(os.path.join(OUT, "events.csv"), "w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["event", "time_s", "alt_agl_m", "speed_ms", "mach", "accel_g"])
        for name, te in rows:
            k = min(np.searchsorted(T, te), N - 1)
            wr.writerow([name, f"{te:.3f}", f"{tr['u'][k]:.1f}", f"{spd[k]:.1f}", f"{tr['mach'][k]:.3f}",
                         f"{np.linalg.norm(f_w[k]) / G0:.2f}"])

    lift = tr["mass"][np.searchsorted(T, 0.0)]
    print(f"dry mass (no motor) {dry:.2f} kg | liftoff {lift:.2f} kg | apogee {tr['u'].max():.1f} m AGL")
    print(f"max speed {spd.max():.1f} m/s  max Mach {tr['mach'].max():.3f}  max boost accel {fmag[T < BURN_END].max():.1f} g  landing impact {fmag[T >= ev['landing']].max():.1f} g")
    for name, te in rows:
        print(f"  {name:14s} t={te:8.3f}")
    i3, i4 = (tr["phase"] == 3), (tr["phase"] == 4)
    print(f"drogue descent {-tr['vu'][i3][-2000:].mean():.1f} m/s  main descent {-tr['vu'][i4][-2000:].mean():.1f} m/s")
    print(f"landing {math.hypot(tr['e'][-1], tr['n'][-1]):.0f} m from pad | GPS no-fix samples {int(lost.sum())}")


if __name__ == "__main__":
    main()
