import numpy as np

import stages


def _load(name):
    return np.genfromtxt(f"data/{name}.csv.gz", delimiter=",", names=True, dtype=None, encoding=None)


def test_detected_stages_match_truth():
    got = {e["stage"]: e for e in stages.detect(_load("imu"), _load("baro"))}
    true = {r["event"]: r for r in _load("events")}
    tol = {"Liftoff": ("liftoff", 0.05), "Engine off (burnout)": ("burnout", 0.2), "Apogee": ("apogee", 1.0),
           "Drogue chute": ("drogue_deploy", 0.05), "Main chute": ("main_deploy", 0.05),
           "Landing": ("landing", 0.05)}
    for stage, (name, dt) in tol.items():
        assert abs(got[stage]["t"] - true[name]["time_s"]) < dt, stage
    assert abs(got["Apogee"]["alt"] - 3000) < 200      # baro reads ~5 % low on a hot day, by design


def test_no_liftoff_on_pad_data():
    imu, baro = _load("imu"), _load("baro")
    assert stages.detect(imu[imu["time_s"] < -1], baro[baro["time_s"] < -1]) == []
