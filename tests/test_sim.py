import rocket_sim as rs


def test_motor_impulse_matches_certification():
    assert abs(rs.I_TOTAL - 6041.7) < 60


def test_baseline_overshoots_target():
    b = rs.simulate(None, 0.0)
    assert rs.TARGET_APOGEE < b["apogee"] < rs.TARGET_APOGEE + 500
    assert max(b["mach"]) < 1.0
    assert b["deploy_t"] is None and max(b["brake"]) == 0


def test_zero_opening_equals_baseline():
    assert rs.simulate(1500.0, 0.0)["apogee"] == rs.simulate(None, 0.0)["apogee"]


def test_more_brake_or_earlier_means_lower_apogee():
    a = [rs.simulate(1500.0, f)["apogee"] for f in (0.0, 0.3, 0.6, 1.0)]
    assert a == sorted(a, reverse=True) and len(set(a)) == 4
    e = [rs.simulate(d, 0.5)["apogee"] for d in (800.0, 1500.0, 2500.0)]
    assert e == sorted(e)


def test_brakes_locked_until_burnout():
    r = rs.simulate(100.0, 1.0)          # asked for 100 m, below burnout altitude
    assert r["deploy_t"] > rs.BURN
    assert all(b == 0 for t, b in zip(r["t"], r["brake"]) if t <= rs.BURN)


def test_brake_rate_limited_by_servo_travel():
    r = rs.simulate(1500.0, 1.0)
    dt = r["t"][1] - r["t"][0]
    assert max(b2 - b1 for b1, b2 in zip(r["brake"], r["brake"][1:])) <= dt / rs.BRAKE_TRAVEL_S + 1e-3


def test_prediction_converges_to_real_apogee():
    r = rs.simulate(1500.0, 0.6)
    assert abs(r["pred"][-1] - r["apogee"]) < 5
    i = next(i for i, t in enumerate(r["t"]) if t > r["deploy_t"] + 1)
    assert abs(r["pred"][i] - r["apogee"]) < 20   # once brakes are set, prediction is honest


def test_some_setting_hits_target_within_10m():
    best = min((abs(rs.simulate(float(d), f / 100)["apogee"] - rs.TARGET_APOGEE), d, f)
               for d in range(1000, 2600, 100) for f in range(10, 101, 10))
    assert best[0] < 10, best


def test_lighter_airbrake_material_flies_higher():
    ap = {m: rs.simulate(None, 0.0, m)["apogee"] for m in rs.MATERIALS}
    masses = {m: rs.module_mass(m) for m in rs.MATERIALS}
    order = sorted(rs.MATERIALS, key=masses.get)
    assert [ap[m] for m in order] == sorted(ap.values(), reverse=True)


def test_closed_brakes_carry_no_stress():
    assert max(rs.simulate(None, 0.0, "PLA (3D printed)")["stress"]) == 0


def test_weak_plates_tear_off_and_rocket_climbs_higher():
    pla = rs.simulate(700.0, 1.0, "PLA thin (1 mm)")
    alu = rs.simulate(700.0, 1.0, "Aluminium 6061-T6")
    assert alu["fail"] is None and pla["fail"] is not None
    f = pla["fail"]
    assert f["stress"] > f["strength"] and f["t"] > rs.BURN
    assert all(b == 0 for t, b in zip(pla["t"], pla["brake"]) if t > f["t"] + 0.01)
    rs.MATERIALS["PLA unbreakable"] = dict(rs.MATERIALS["PLA thin (1 mm)"], strength=1e9)
    try:
        held = rs.simulate(700.0, 1.0, "PLA unbreakable")
    finally:
        del rs.MATERIALS["PLA unbreakable"]
    assert held["fail"] is None and pla["apogee"] > held["apogee"] + 100


def test_gentle_opening_keeps_thin_pla_intact():
    assert rs.simulate(1500.0, 0.4, "PLA thin (1 mm)")["fail"] is None


def test_real_flaps_too_stiff_to_break_in_normal_pla():
    assert rs.simulate(700.0, 1.0, "PLA (3D printed)")["fail"] is None


def test_autopilot_hits_target_with_every_material_without_breaking_flaps():
    for m in rs.MATERIALS:
        r = rs.simulate(None, 0.0, m, auto=True)
        assert abs(r["apogee"] - rs.TARGET_APOGEE) < 5, (m, r["apogee"])
        assert r["fail"] is None
        assert max(s for s in r["stress"]) <= rs.AUTO_STRESS_MARGIN * rs.MATERIALS[m]["strength"] + 0.1
        assert all(b == 0 for t, b in zip(r["t"], r["brake"]) if t <= rs.BURN)
