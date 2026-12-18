import marimo

__generated_with = "0.26.1"
app = marimo.App(width="full", app_title="Alasvers · Airbrake Mission Control", css_file="theme.css")


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import numpy as np
    import plotly.graph_objects as go

    import i18n
    import link
    import rocket_sim as rs
    import stages
    from flight_widget import FlightWidget

    TEAM = "Alasvers"
    SLOGAN = "Македонија повторно твоја"   # sponsor slogan: on the rocket body and in the flight view
    _logo = mo.notebook_dir() / "assets" / "brand_logo.png"   # put the official logo file here
    BRAND_LOGO = ("data:image/png;base64," + __import__("base64").b64encode(_logo.read_bytes()).decode()
                  if _logo.exists() else "")
    COUNTDOWN = 3.0
    return BRAND_LOGO, COUNTDOWN, FlightWidget, SLOGAN, TEAM, go, i18n, link, mo, np, rs, stages


@app.cell(hide_code=True)
def _(mo):
    lang = mo.ui.radio({"МК": "mk", "EN": "en"}, value="МК", inline=True)
    mo.Html(f'<div class="lang-bar">{lang}</div>')
    return (lang,)


@app.cell(hide_code=True)
def _(TEAM, i18n, lang, mo, rs):
    _T, _tg = i18n.TXT[lang.value], i18n.num(rs.TARGET_APOGEE, lang.value)
    mo.Html(f"""
    <div class="hero">
      <div class="kicker">{_T["kicker"].format(team=TEAM.upper())}</div>
      <h1>{_T["h1"].format(target=_tg)}</h1>
      <p>{_T["hero"].format(target=_tg, n=rs.BRAKE_PLATES)}</p>
    </div>""")
    return


@app.cell(hide_code=True)
def _(i18n, lang, link, mo, rs):
    _T, _ports = i18n.TXT[lang.value], link.ports()
    deploy_alt = mo.ui.slider(700, 3000, step=50, value=1500, label=_T["deploy_alt"], show_value=True, full_width=True)
    amount = mo.ui.slider(0, 100, step=5, value=40, label=_T["amount"], show_value=True, full_width=True)
    speed = mo.ui.dropdown(dict(zip(_T["speeds"], [1.0, 0.5, 0.25])), value=_T["speeds"][1], label=_T["playback"])
    port = mo.ui.dropdown([link.SIM_ONLY] + _ports, value=_ports[0] if _ports else link.SIM_ONLY,
                          label=_T["hardware"])
    pilot = mo.ui.text(placeholder=_T["pilot_ph"], label=_T["pilot"])
    _mats = {f"{i18n.material(m, lang.value)} · {rs.module_mass(m) * 1000:.0f} g": m for m in rs.MATERIALS}
    material = mo.ui.dropdown(_mats, value=next(k for k, v in _mats.items() if v == rs.DEFAULT_MATERIAL),
                              label=_T["material"])
    auto = mo.ui.switch(label=_T["auto"])
    launch = mo.ui.run_button(label=_T["launch"], kind="danger", full_width=True)
    mo.Html(f"""<div class="controls">{mo.hstack(
        [mo.vstack([deploy_alt, amount, material, auto], gap=1.0), mo.vstack([pilot, speed, port], gap=0.6),
         mo.vstack([launch], justify="center")], widths=[3, 2, 1.2], gap=2)}</div>""")
    return amount, auto, deploy_alt, launch, material, pilot, port, speed


@app.cell(hide_code=True)
def _(mo):
    get_board, set_board = mo.state([])
    return get_board, set_board


@app.cell(hide_code=True)
def _(BRAND_LOGO, COUNTDOWN, FlightWidget, SLOGAN, TEAM, amount, auto, deploy_alt, i18n, lang, launch, link, material,
      mo, pilot, port, rs, set_board, speed):
    if not launch.value:
        link.stop()   # controls changed after a flight: view resets, so the real plates close too
    base = rs.simulate(None, 0.0, material.value)   # same rocket, brakes kept closed
    idle = not launch.value       # before LAUNCH: rocket stands on the launch rail, nothing flies
    brk = (base if idle else rs.simulate(None, 0.0, material.value, auto=True) if auto.value
           else rs.simulate(float(deploy_alt.value), amount.value / 100, material.value))
    _T = i18n.TXT[lang.value]
    hw = link.get(port.value)
    meta = dict(target=rs.TARGET_APOGEE, team=TEAM, plates=rs.BRAKE_PLATES, max_ext_mm=rs.BRAKE_MAX_EXT * 1000,
                servo_deg=rs.BRAKE_SERVO_DEG, burn=rs.BURN, countdown=COUNTDOWN, hw=hw is not None,
                deploy_alt=deploy_alt.value, amount=amount.value / 100, idle=idle, brand_logo=BRAND_LOGO, slogan=SLOGAN,
                material=i18n.material(material.value, lang.value), auto=auto.value, lang=lang.value,
                strength=rs.MATERIALS[material.value]["strength"])
    view = mo.ui.anywidget(FlightWidget(base=base, brk=brk, speed=speed.value, meta=meta))
    if not idle:
        link.run_flight(hw, brk["t"], brk["brake"], speed.value, countdown=COUNTDOWN)
        set_board(lambda b: b + [dict(name=pilot.value.strip() or (_T["autopilot"] if auto.value
                                                                   else f"{_T['flight']} {len(b) + 1}"),
                                      auto=auto.value, open_at=deploy_alt.value, opening=amount.value,
                                      material=material.value,
                                      broke=brk["fail"] is not None,
                                      apogee=brk["apogee"], miss=round(brk["apogee"] - rs.TARGET_APOGEE, 1))])
    view
    return


@app.cell(hide_code=True)
def _(get_board, i18n, lang, mo):
    _T, _l = i18n.TXT[lang.value], lang.value
    _rows = sorted(get_board(), key=lambda r: abs(r["miss"]))
    board_view = mo.md(_T["no_flights"]) if not _rows else mo.ui.table(
        [{"#": i + 1, _T["col_name"]: r["name"],
          _T["col_open"]: _T["auto_cell"] if r["auto"] else r["open_at"],
          _T["col_pct"]: _T["auto_cell"] if r["auto"] else r["opening"],
          _T["col_mat"]: i18n.material(r["material"], _l), _T["col_brakes"]: _T["torn"] if r["broke"] else _T["ok"],
          _T["col_apogee"]: r["apogee"], _T["col_miss"]: r["miss"]} for i, r in enumerate(_rows)],
        selection=None, pagination=False)
    return (board_view,)


@app.cell(hide_code=True)
def _(go, i18n, lang, mo, np, stages):
    _T, _l = i18n.TXT[lang.value], lang.value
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
                        xaxis_title=_T["time_axis"], yaxis_title=ytitle,
                        legend=dict(orientation="h", y=1.12, x=1, xanchor="right"))
        if xmax:
            f.update_xaxes(range=[-2, xmax])
        return f

    _alt_fig = _fig(_T["f_alt"], _T["y_alt"], [
        (_t["time_s"], _t["alt_agl_m"], _T["tr_true"], 3, "#ffb347"),
        (_b["time_s"], _b["baro_alt_agl_m"], _T["tr_baro"], 1.2, "#38e1c5"),
        (_g["time_s"], _g["alt_msl_m"] - 1401, _T["tr_gps"], 1.5, "#9fb6ff")])
    for _k, _e in enumerate(e for e in _stages if e["stage"] != "Max acceleration"):
        _alt_fig.add_vline(x=_e["t"], line=dict(color="rgba(255,138,61,0.5)", dash="dot", width=1),
                           annotation=dict(text=i18n.stage(_e["stage"], _l), textangle=-90, font=dict(size=10, color="#ff8a3d"),
                                           yanchor="top", y=0.95 - 0.12 * (_k % 2)))
    _stage_table = mo.ui.table([
        {_T["st_stage"]: i18n.stage(e["stage"], _l), _T["st_det"]: round(e["t"], 2),
         _T["st_true"]: round(_true[_map[e["stage"]]][0], 2),
         _T["st_err"]: round(e["t"] - _true[_map[e["stage"]]][0], 2),
         _T["st_balt"]: round(e["alt"], 0), _T["st_talt"]: round(_true[_map[e["stage"]]][1], 0),
         _T["st_info"]: e["info"]} for e in _stages], selection=None, pagination=False)
    data_view = mo.vstack([
        mo.md(_T["data_intro"]),
        mo.md(_T["data_stages"]),
        _stage_table,
        _alt_fig,
        mo.hstack([
            _fig(_T["f_acc"], "g", [
                (_i["time_s"], _i["acc_x_g"], _T["tr_lowg"], 1, "#ff8a3d"),
                (_i["time_s"], _i["hg_acc_x_g"], _T["tr_highg"], 1, "#ff4d6d")], xmax=30),
            _fig(_T["f_gyro"], "°/s", [
                (_i["time_s"], _i["gyro_x_dps"], _T["roll"], 1, "#ffd166"),
                (_i["time_s"], _i["gyro_y_dps"], _T["pitch"], 1, "#38e1c5"),
                (_i["time_s"], _i["gyro_z_dps"], _T["yaw"], 1, "#9fb6ff")], xmax=30)], widths=[1, 1]),
    ])
    return (data_view,)


@app.cell(hide_code=True)
def _(i18n, lang, link, mo, port):
    _T = i18n.TXT[lang.value]
    hw_link = link.get(port.value)   # open the port as soon as it is picked (Arduino reboots ~2 s)
    test_pct = mo.ui.slider(0, 100, step=10, value=50, label=_T["hw_test"], show_value=True)
    test_btn = mo.ui.run_button(label=_T["hw_btn"])
    return hw_link, test_btn, test_pct


@app.cell(hide_code=True)
def _(hw_link, i18n, lang, link, mo, port, test_btn, test_pct):
    _T = i18n.TXT[lang.value]
    import time as _time

    if hw_link is None:
        _status = mo.callout(mo.md(_T["hw_none"].format(port=port.value, ports=", ".join(link.ports()) or _T["hw_none_ports"])
                                   + (_T["hw_err"].format(err=link.last_error) if link.last_error else "")), kind="warn")
    elif test_btn.value:
        _echo = []
        _t0 = _time.monotonic()
        while _time.monotonic() - _t0 < 3:
            _echo.append(hw_link.send(test_pct.value / 100))
            _time.sleep(0.05)
        hw_link.send(0)
        _ok = hw_link.ok and _echo[-1] is not None
        _status = mo.callout(mo.md(_T["hw_echo"].format(pct=test_pct.value, echo=_echo[-1])
                                   + (_T["hw_ok"] if _ok else _T["hw_bad"])),
                             kind="success" if _ok else "danger")
    else:
        _status = mo.callout(mo.md(_T["hw_idle"].format(port=hw_link.port)),
                             kind="info")
    hw_view = mo.vstack([mo.hstack([test_pct, test_btn], justify="start", gap=2), _status])
    return (hw_view,)


@app.cell(hide_code=True)
def _(i18n, lang, mo, rs):
    _l, _b = lang.value, rs.simulate(None, 0.0)
    _q_burn = 0.5 * rs.air_density(_b["burnout_alt"]) * _b["v"][int(rs.BURN / 0.05)] ** 2

    def _row(m):
        p = rs.MATERIALS[m]
        safe = max(x for x in range(101) if rs.plate_stress(_q_burn, x / 100, m) <= p["strength"] or x == 0)
        return (f"| {i18n.material(m, _l)} | {rs.module_mass(m) * 1000:.0f} g | {p['t']} mm | {p['strength']} MPa | "
                f"{i18n.num(rs.simulate(None, 0.0, m)['apogee'], _l)} m | {safe} % | {i18n.note(m, p['note'], _l)} |")

    params_view = mo.md(i18n.TXT[_l]["params"].format(
        diam=f"{rs.DIAM * 1000:.0f}", n=rs.BRAKE_PLATES, width=f"{rs.BRAKE_PLATE_WIDTH * 1000:.0f}",
        mass=f"{rs.DRY_MASS + rs.MOTOR_TOTAL:.1f}", cd=rs.BRAKE_CD, impulse=i18n.num(rs.I_TOTAL, _l),
        ext=f"{rs.BRAKE_MAX_EXT * 1000:.0f}", deg=f"{rs.BRAKE_SERVO_DEG:.0f}", vmax=f"{max(_b['v']):.0f}",
        mach=f"{max(_b['mach']):.2f}", travel=rs.BRAKE_TRAVEL_S, burn=rs.BURN, balt=f"{_b['burnout_alt']:.0f}",
        apogee=i18n.num(_b["apogee"], _l), apt=f"{_b['apogee_t']:.1f}", target=i18n.num(rs.TARGET_APOGEE, _l),
        rows="\n".join(_row(m) for m in rs.MATERIALS)))
    return (params_view,)


@app.cell(hide_code=True)
def _(board_view, data_view, hw_view, i18n, lang, mo, params_view, rs):
    _T = i18n.TXT[lang.value]
    mo.Html(f"""<div class="extras">{mo.accordion({
        _T["acc_board"].format(target=i18n.num(rs.TARGET_APOGEE, lang.value)): board_view,
        _T["acc_data"]: data_view,
        _T["acc_params"]: params_view,
        _T["acc_hw"]: hw_view,
        _T["acc_math"]: mo.md((mo.notebook_dir() / "docs" / ("MATH.mk.md" if lang.value == "mk" else "MATH.md"))
                              .read_text(encoding="utf-8")),
    }, multiple=True)}</div>""")
    return


if __name__ == "__main__":
    app.run()
