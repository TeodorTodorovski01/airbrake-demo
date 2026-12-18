"""Find the flight stages in logged sensor data (IMU + barometer only, no truth), after the flight.

Works on the CSV columns in data/ (imu: time_s, acc_x_g ..., hg_acc_*; baro: time_s, pressure_pa,
baro_alt_agl_m). acc_x is the rocket's long axis, nose up. All outputs are metric.
"""
import numpy as np

G = 9.80665


def _smooth(x, n):
    return np.convolve(x, np.ones(n) / n, mode="same")


def _held(mask, n, start=0):
    """First index >= start where mask stays true for n samples in a row, or None."""
    run = np.convolve(mask[start:].astype(int), np.ones(n, int), mode="valid")
    i = np.flatnonzero(run == n)
    return start + int(i[0]) if len(i) else None


def detect(imu, baro):
    """Return a list of dicts: stage, t (s), alt (m above pad, barometer), info."""
    ti, ax = imu["time_s"], imu["acc_x_g"]
    a_hi = np.sqrt(imu["hg_acc_x_g"] ** 2 + imu["hg_acc_y_g"] ** 2 + imu["hg_acc_z_g"] ** 2)
    tb, p, alt = baro["time_s"], baro["pressure_pa"], baro["baro_alt_agl_m"]
    rate_i, rate_b = 1 / np.median(np.diff(ti)), 1 / np.median(np.diff(tb))
    alt_s = _smooth(alt, max(int(0.5 * rate_b), 1))
    at = lambda t: float(np.interp(t, tb, alt_s))
    out = []

    # liftoff: thrust pushes > 2 g along the axis for 50 ms
    i0 = _held(ax > 2.0, int(0.05 * rate_i))
    if i0 is None:
        return out
    out.append(dict(stage="Liftoff", t=ti[i0], alt=at(ti[i0]), info="acceleration > 2 g for 50 ms"))

    # engine off: axial acceleration turns negative (drag now bigger than thrust)
    ax_s = _smooth(ax, int(0.05 * rate_i))
    i1 = _held(ax_s < 0.0, int(0.05 * rate_i), i0)
    boost = slice(i0, i1)
    peak = float(ax_s[boost].max())
    v = np.cumsum((ax[boost] - 1.0) * G) / rate_i        # assumes near-vertical boost
    out.append(dict(stage="Max acceleration", t=ti[i0 + int(np.argmax(ax_s[boost]))],
                    alt=at(ti[i0 + int(np.argmax(ax_s[boost]))]), info=f"{peak:.1f} g"))
    out.append(dict(stage="Engine off (burnout)", t=ti[i1], alt=at(ti[i1]),
                    info=f"speed ≈ {v.max():.0f} m/s (integrated accelerometer)"))

    # apogee: highest point of the smoothed barometer altitude
    after = tb > ti[i1]
    k = np.flatnonzero(after)[int(np.argmax(alt_s[after]))]
    out.append(dict(stage="Apogee", t=tb[k], alt=float(alt_s[k]), info="peak of barometer altitude"))

    # ejection charges: sudden pressure jump in the av-bay after apogee
    dpdt = np.diff(p) * rate_b
    jumps = [j for j in np.flatnonzero(dpdt > 5000) if tb[j] > tb[k] - 2]
    events = []
    for j in jumps:                                      # one event per charge, at least 5 s apart
        if not events or tb[j] - tb[events[-1]] > 5:
            events.append(j)
    names = ["Drogue chute", "Main chute"]
    for name, j in zip(names, events):
        out.append(dict(stage=name, t=tb[j], alt=at(tb[j - 1]), info="ejection-charge pressure spike"))

    # landing: impact spike on the high-g accelerometer after the last chute
    if events:
        i_land = _held(a_hi > 5.0, 1, int(np.searchsorted(ti, tb[events[-1]] + 5)))
        if i_land is not None:
            out.append(dict(stage="Landing", t=ti[i_land], alt=at(ti[i_land]),
                            info=f"impact {a_hi[i_land:i_land + int(0.1 * rate_i)].max():.0f} g"))
    # descent rates under each chute (straight-line fit, skipping the opening transients)
    ts = {e["stage"]: e["t"] for e in out}
    for name, a, b in (("Drogue chute", "Drogue chute", "Main chute"), ("Main chute", "Main chute", "Landing")):
        if a in ts and b in ts:
            m = (tb > ts[a] + 5) & (tb < ts[b] - 3)
            if m.sum() > 10:
                rate = -np.polyfit(tb[m], alt[m], 1)[0]
                next(e for e in out if e["stage"] == name)["info"] += f", descent {rate:.1f} m/s"
    return sorted(out, key=lambda e: e["t"])
