import marimo

__generated_with = "0.26.1"
app = marimo.App(width="full", app_title="Alasvers · Airbrake Mission Control", css_file="theme.css")


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import numpy as np
    import plotly.graph_objects as go

    import link
    import rocket_sim as rs
    import stages
    from flight_widget import FlightWidget

    TEAM = "Alasvers"
    BRAND = "VMRO-DPMNE"   # sponsor band on the rocket body; "" to hide
    SLOGAN = ""            # paste the sponsor's exact slogan text here (shown in the flight view)
    _logo = mo.notebook_dir() / "assets" / "brand_logo.png"   # put the official logo file here
    BRAND_LOGO = ("data:image/png;base64," + __import__("base64").b64encode(_logo.read_bytes()).decode()
                  if _logo.exists() else "")
    COUNTDOWN = 3.0
    return BRAND, BRAND_LOGO, COUNTDOWN, FlightWidget, SLOGAN, TEAM, go, link, mo, np, rs, stages


@app.cell(hide_code=True)
def _(TEAM, mo, rs):
    mo.Html(f"""
    <div class="hero">
      <div class="kicker">{TEAM.upper()} ROCKETRY · AIRBRAKE MISSION CONTROL</div>
      <h1>Can you stop the rocket at exactly <span>3,048 m</span>?</h1>
      <p>Without help our rocket flies past the {rs.TARGET_APOGEE:,.0f} m target. Pick the altitude where the
      {rs.BRAKE_PLATES} airbrake plates slide out and how far, then launch. The real airbrake on the table
      moves at the same moment as the simulation.</p>
    </div>""")
    return


@app.cell(hide_code=True)
def _(link, mo, rs):
    _ports = link.ports()
    deploy_alt = mo.ui.slider(700, 3000, step=50, value=1500, label="Open the airbrakes at (m)",
                              show_value=True, full_width=True)
    amount = mo.ui.slider(0, 100, step=5, value=40, label="How far they open (%)", show_value=True,
                          full_width=True)
    speed = mo.ui.dropdown({"Real time (1×)": 1.0, "Slow (0.5×)": 0.5, "Slow-mo (0.25×)": 0.25},
                           value="Slow (0.5×)", label="Playback")
    port = mo.ui.dropdown([link.SIM_ONLY] + _ports, value=_ports[0] if _ports else link.SIM_ONLY,
                          label="Airbrake hardware")
    pilot = mo.ui.text(placeholder="e.g. Minister", label="Flight director")
    material = mo.ui.dropdown({f"{m} · {rs.module_mass(m) * 1000:.0f} g": m for m in rs.MATERIALS},
                              value=f"{rs.DEFAULT_MATERIAL} · {rs.module_mass(rs.DEFAULT_MATERIAL) * 1000:.0f} g",
                              label="Airbrake material")
    launch = mo.ui.run_button(label="🚀  LAUNCH", kind="danger", full_width=True)
    mo.Html(f"""<div class="controls">{mo.hstack(
        [mo.vstack([deploy_alt, amount, material], gap=1.0), mo.vstack([pilot, speed, port], gap=0.6),
         mo.vstack([launch], justify="center")], widths=[3, 2, 1.2], gap=2)}</div>""")
    return amount, deploy_alt, launch, material, pilot, port, speed


@app.cell(hide_code=True)
def _(mo):
    get_board, set_board = mo.state([])
    return get_board, set_board


@app.cell(hide_code=True)
def _(BRAND, BRAND_LOGO, COUNTDOWN, FlightWidget, SLOGAN, TEAM, amount, deploy_alt, launch, link, material, mo, pilot, port, rs,
      set_board, speed):
    if not launch.value:
        link.stop()   # controls changed after a flight: view resets, so the real plates close too
    base = rs.simulate(None, 0.0, material.value)   # same rocket, brakes kept closed
    idle = not launch.value       # before LAUNCH: rocket stands on the launch rail, nothing flies
    brk = base if idle else rs.simulate(float(deploy_alt.value), amount.value / 100, material.value)
    hw = link.get(port.value)
    meta = dict(target=rs.TARGET_APOGEE, team=TEAM, plates=rs.BRAKE_PLATES, max_ext_mm=rs.BRAKE_MAX_EXT * 1000,
                servo_deg=rs.BRAKE_SERVO_DEG, burn=rs.BURN, countdown=COUNTDOWN, hw=hw is not None,
                deploy_alt=deploy_alt.value, amount=amount.value / 100, idle=idle, brand=BRAND, brand_logo=BRAND_LOGO, slogan=SLOGAN,
                material=material.value, strength=rs.MATERIALS[material.value]["strength"])
    view = mo.ui.anywidget(FlightWidget(base=base, brk=brk, speed=speed.value, meta=meta))
    if not idle:
        link.run_flight(hw, brk["t"], brk["brake"], speed.value, countdown=COUNTDOWN)
        set_board(lambda b: b + [dict(name=pilot.value.strip() or f"Flight {len(b) + 1}",
                                      open_at=deploy_alt.value, opening=amount.value, material=material.value,
                                      broke=brk["fail"] is not None,
                                      apogee=brk["apogee"], miss=round(brk["apogee"] - rs.TARGET_APOGEE, 1))])
    view
    return


@app.cell(hide_code=True)
def _(get_board, mo):
    _rows = sorted(get_board(), key=lambda r: abs(r["miss"]))
    board_view = mo.md("No flights yet.") if not _rows else mo.ui.table(
        [{"#": i + 1, "Flight director": r["name"], "Open at (m)": r["open_at"], "Opening (%)": r["opening"],
          "Material": r["material"], "Airbrakes": "TORN OFF" if r["broke"] else "OK",
          "Apogee (m)": r["apogee"], "Miss (m)": r["miss"]} for i, r in enumerate(_rows)],
        selection=None, pagination=False)
    return (board_view,)


@app.cell(hide_code=True)
def _(go, mo, np, stages):
    def _load(name):
        return np.genfromtxt(mo.notebook_dir() / "data" / f"{name}.csv.gz", delimiter=",", names=True)

    _b_full, _i_full = _load("baro"), _load("imu")
    _stages = stages.detect(_i_full, _b_full)          # sensors only, no truth
    _ev = np.genfromtxt(mo.notebook_dir() / "data" / "events.csv.gz", delimiter=",", names=True,
                        dtype=None, encoding=None)
    _true = {r["event"]: (r["time_s"], r["alt_agl_m"]) for r in _ev}
    _map = {"Liftoff": "liftoff", "Max acceleration": "max_accel", "Engine off (burnout)": "burnout",
            "Apogee": "apogee", "Drogue chute": "drogue_deploy", "Main chute": "main_deploy",
            "Landing": "landing"}
    _t, _b, _g = _load("truth")[::10], _b_full[::2], _load("gps")
    _i = _i_full[(_i_full["time_s"] < 30)][::2]   # boost + coast at 100 Hz keeps the page light

    def _fig(title, ytitle, traces, xmax=None):
        f = go.Figure([go.Scattergl(x=x, y=y, name=n, mode="lines", line=dict(width=w, color=c))
                       for x, y, n, w, c in traces])
        f.update_layout(template="plotly_dark", title=title, height=330, paper_bgcolor="rgba(0,0,0,0)",
                        plot_bgcolor="rgba(10,16,36,0.6)", margin=dict(l=50, r=20, t=50, b=40),
                        xaxis_title="time from ignition (s)", yaxis_title=ytitle,
                        legend=dict(orientation="h", y=1.12, x=1, xanchor="right"))
        if xmax:
            f.update_xaxes(range=[-2, xmax])
        return f

    _alt_fig = _fig("Altitude: truth vs barometer vs GPS, with detected stages", "m above pad", [
        (_t["time_s"], _t["alt_agl_m"], "true altitude", 3, "#ffb347"),
        (_b["time_s"], _b["baro_alt_agl_m"], "barometer (MS5611)", 1.2, "#38e1c5"),
        (_g["time_s"], _g["alt_msl_m"] - 1401, "GPS (u-blox M9N)", 1.5, "#9fb6ff")])
    for _k, _e in enumerate(e for e in _stages if e["stage"] != "Max acceleration"):
        _alt_fig.add_vline(x=_e["t"], line=dict(color="rgba(255,138,61,0.5)", dash="dot", width=1),
                           annotation=dict(text=_e["stage"], textangle=-90, font=dict(size=10, color="#ff8a3d"),
                                           yanchor="top", y=0.95 - 0.12 * (_k % 2)))
    _stage_table = mo.ui.table([
        {"Stage": e["stage"], "Detected (s)": round(e["t"], 2),
         "True (s)": round(_true[_map[e["stage"]]][0], 2),
         "Error (s)": round(e["t"] - _true[_map[e["stage"]]][0], 2),
         "Baro altitude (m)": round(e["alt"], 0), "True altitude (m)": round(_true[_map[e["stage"]]][1], 0),
         "How / extra": e["info"]} for e in _stages], selection=None, pagination=False)
    data_view = mo.vstack([
        mo.md("A full 3 km reference flight with realistic sensor noise (see `tools/sim_flight.py`). "
              "This is the kind of data our flight computer logs and the airbrake software must handle."),
        mo.md("**Flight stages found from the sensors alone** (IMU + barometer, `stages.py`), checked "
              "against the true events. The barometer reads ~5 % low because the standard-atmosphere "
              "formula assumes 15 °C and this flight is on a 30 °C day."),
        _stage_table,
        _alt_fig,
        mo.hstack([
            _fig("Acceleration along the rocket", "g", [
                (_i["time_s"], _i["acc_x_g"], "low-g IMU (±16 g)", 1, "#ff8a3d"),
                (_i["time_s"], _i["hg_acc_x_g"], "high-g (±200 g)", 1, "#ff4d6d")], xmax=30),
            _fig("Rotation rate (gyro)", "deg/s", [
                (_i["time_s"], _i["gyro_x_dps"], "roll", 1, "#ffd166"),
                (_i["time_s"], _i["gyro_y_dps"], "pitch", 1, "#38e1c5"),
                (_i["time_s"], _i["gyro_z_dps"], "yaw", 1, "#9fb6ff")], xmax=30)], widths=[1, 1]),
    ])
    return (data_view,)


@app.cell(hide_code=True)
def _(link, mo, port):
    hw_link = link.get(port.value)   # open the port as soon as it is picked (Arduino reboots ~2 s)
    test_pct = mo.ui.slider(0, 100, step=10, value=50, label="Test opening (%)", show_value=True)
    test_btn = mo.ui.run_button(label="Hold for 3 s, then close")
    return hw_link, test_btn, test_pct


@app.cell(hide_code=True)
def _(hw_link, link, mo, port, test_btn, test_pct):
    import time as _time

    if hw_link is None:
        _status = mo.callout(mo.md(f"**No airbrake connected** ({port.value}). Plug in the Arduino and restart "
                                   f"the app. Ports found: {', '.join(link.ports()) or 'none'}."
                                   + (f" Last error: `{link.last_error}`" if link.last_error else "")), kind="warn")
    elif test_btn.value:
        _echo = []
        _t0 = _time.monotonic()
        while _time.monotonic() - _t0 < 3:
            _echo.append(hw_link.send(test_pct.value / 100))
            _time.sleep(0.05)
        hw_link.send(0)
        _ok = hw_link.ok and _echo[-1] is not None
        _status = mo.callout(mo.md(f"Commanded **{test_pct.value} %**, Arduino reports **{_echo[-1]} %**. "
                                   + ("Link OK ✅" if _ok else "No answer from the Arduino ❌")),
                             kind="success" if _ok else "danger")
    else:
        _status = mo.callout(mo.md(f"Airbrake on **{hw_link.port}**. Press the button to test the servo."),
                             kind="info")
    hw_view = mo.vstack([mo.hstack([test_pct, test_btn], justify="start", gap=2), _status])
    return (hw_view,)


@app.cell(hide_code=True)
def _(mo, rs):
    _b = rs.simulate(None, 0.0)
    _q_burn = 0.5 * rs.air_density(_b["burnout_alt"]) * _b["v"][int(rs.BURN / 0.05)] ** 2

    def _row(m):
        p = rs.MATERIALS[m]
        safe = min(1.0, (p["strength"] / rs.plate_stress(_q_burn, 1.0, m)) ** 0.5)
        return (f"| {m} | {rs.module_mass(m) * 1000:.0f} g | {p['t']} mm | {p['strength']} MPa | "
                f"{rs.simulate(None, 0.0, m)['apogee']:,.0f} m | {safe * 100:.0f} % | {p['note']} |")

    _mat_rows = "\n".join(_row(m) for m in rs.MATERIALS)
    params_view = mo.md(f"""
| Rocket | | Airbrakes | |
|---|---|---|---|
| Airframe | {rs.DIAM * 1000:.0f} mm | Sliding plates | {rs.BRAKE_PLATES} × {rs.BRAKE_PLATE_WIDTH * 1000:.0f} mm wide |
| Liftoff mass | {rs.DRY_MASS + rs.MOTOR_TOTAL:.1f} kg | Drag coefficient | {rs.BRAKE_CD} |
| Motor | Cesaroni M1670, {rs.I_TOTAL:,.0f} Ns | Max travel | {rs.BRAKE_MAX_EXT * 1000:.0f} mm (spiral cam, {rs.BRAKE_SERVO_DEG:.0f}° servo) |
| Peak speed | {max(_b['v']):.0f} m/s (Mach {max(_b['mach']):.2f}) | Full travel | {rs.BRAKE_TRAVEL_S} s |
| Burnout | {rs.BURN} s at {_b['burnout_alt']:.0f} m | Allowed | only after burnout |
| Apogee, no brakes | {_b['apogee']:,.0f} m at {_b['apogee_t']:.1f} s | Target | {rs.TARGET_APOGEE:,.0f} m |

**Airbrake materials** (plates + spiral cam; stability assumed the same for all).
"Safe opening" = widest opening that survives the air pressure right after burnout, the hardest moment.

| Material | Plates + cam | Plate thickness | Strength | Apogee, no brakes | Safe opening after burnout | Note |
|---|---|---|---|---|---|---|
{_mat_rows}

Edit `rocket_sim.py` to put in your own rocket (numbers from OpenRocket).
""")
    return (params_view,)


@app.cell(hide_code=True)
def _(board_view, data_view, hw_view, mo, params_view):
    mo.accordion({
        "🏆 Leaderboard: closest to 3,048 m": board_view,
        "📈 Sensor data from a 3 km flight": data_view,
        "🚀 Rocket and airbrake parameters": params_view,
        "🔧 Hardware check": hw_view,
    }, multiple=True)
    return


if __name__ == "__main__":
    app.run()
