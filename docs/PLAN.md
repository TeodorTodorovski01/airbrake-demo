# Plan

Goal: impress guests with a live, good-looking airbrake demo. Guests choose when the brakes open and how far, watch
the flight, and see the real airbrake move at the same time.

## Done (2026-12-18)
- [x] Physics model with an airbrake drag term, plus tests (`rocket_sim.py`, `tests/test_sim.py`)
- [x] marimo app: hero, controls, live flight widget, result card, leaderboard, sensor charts, parameters, hardware check
- [x] Live widget: two overlapping lines, countdown, rocket with 3 sliding flaps from the team CAD (side view + top view with the spiral-slot cam plate), readouts, predicted apogee
- [x] Serial link + servo timeline thread, tested against a fake Arduino (`tests/test_link.py`)
- [x] Arduino firmware with rate limit, 1 s safety timeout and optional arm switch. Compiles for Uno and Nano
- [x] Stage detection from sensors (`stages.py`): liftoff, max acceleration, engine off, apogee, drogue, main, landing, plus descent rates. Shown in the app against the true events
- [x] Metric units only in the UI
- [x] Launcher scene from the team CAD image: rocket on the rail before launch, slides off at liftoff
- [x] Airbrake materials (aluminium, PLA, carbon fibre, steel sheet): mass changes the flight, and plates tear off above their strength. Shown as an unstable rocket climbing higher
- [x] Sponsor logo on the fins + header, slogan along the body (`SLOGAN`, `assets/brand_logo.png`)
- [x] Docs: README, wiring, protocol, testing, demo-day checklist

- [x] Macedonian / English switch (`i18n.py`, `TXT` in the widget)
- [x] Autopilot: model-predictive controller, bisection on predicted apogee with an 80 % stress cap, re-planned at 4 Hz (`rocket_sim.autopilot`)
- [x] Projector mode (full screen, flight view fills the screen)
- [x] Math section in the app + docs/MATH.md, docs/MATH.mk.md
- [x] Airbrake geometry from the team CAD (3 curved flaps, 20 mm, 100° cam); firmware OPEN_DEG set to 100

## Decisions
- **marimo over Jupyter:** `marimo run` gives a clean app with the code hidden, with built-in reactive controls.
- **Brake plan is set before launch.** A live mid-flight button was left out because marimo blocks the UI while a cell runs.
- **Servo timeline is pre-computed and played on the shared clock.** The sim does not read the servo echo back; the echo shows up in the hardware check. This keeps the show deterministic.
- **Brakes open only after burnout,** as competition rules require. Their speed is limited by `BRAKE_TRAVEL_S`.

## Next (needs input from the team)
- [ ] Real rocket numbers: OpenRocket `.ork` file, or mass, diameter, motor and Cd. Put them in `rocket_sim.py`.
- [ ] Real plate size and travel, spiral cam angle (`BRAKE_SERVO_DEG`), servo model and Arduino model. Calibrate `CLOSED_DEG` / `OPEN_DEG` in the firmware.
- [ ] Team logo and colors. A native speaker should proofread the Macedonian text.
- [ ] Bench test with the real servo, then a full rehearsal on the demo laptop and projector (see DEMO_DAY.md).
- [ ] Real flight computer: run the same autopilot on sensor data (Kalman filter on barometer + IMU).
