# Plan

Goal: impress guests with a live, good-looking airbrake demo. Guests choose when the brakes open and how far, watch
the flight, and see the real airbrake move at the same time.

## Done (2026-12-18)
- [x] Physics model with an airbrake drag term, plus tests (`rocket_sim.py`, `tests/test_sim.py`)
- [x] marimo app: hero, controls, live flight widget, result card, leaderboard, sensor charts, parameters, hardware check
- [x] Live widget: two overlapping lines, countdown, rocket with 4 sliding plates (side view + top view with the spiral cam), readouts, predicted apogee
- [x] Serial link + servo timeline thread, tested against a fake Arduino (`tests/test_link.py`)
- [x] Arduino firmware with rate limit, 1 s safety timeout and optional arm switch. Compiles for Uno and Nano
- [x] Stage detection from sensors (`stages.py`): liftoff, max acceleration, engine off, apogee, drogue, main, landing, plus descent rates. Shown in the app against the true events
- [x] Metric units only in the UI
- [x] Docs: README, wiring, protocol, testing, demo-day checklist

## Decisions
- **marimo over Jupyter:** `marimo run` gives a clean app with the code hidden, with built-in reactive controls.
- **Brake plan is set before launch.** A live mid-flight button was left out because marimo blocks the UI while a cell runs.
- **Servo timeline is pre-computed and played on the shared clock.** The sim does not read the servo echo back; the echo shows up in the hardware check. This keeps the show deterministic.
- **Brakes open only after burnout,** as competition rules require. Their speed is limited by `BRAKE_TRAVEL_S`.

## Next (needs input from the team)
- [ ] Real rocket numbers: OpenRocket `.ork` file, or mass, diameter, motor and Cd. Put them in `rocket_sim.py`.
- [ ] Real plate size and travel, spiral cam angle (`BRAKE_SERVO_DEG`), servo model and Arduino model. Calibrate `CLOSED_DEG` / `OPEN_DEG` in the firmware.
- [ ] Logo and colors. Macedonian text if the guests want it.
- [ ] Bench test with the real servo, then a full rehearsal on the demo laptop and projector (see DEMO_DAY.md).
- [ ] Optional: an "auto" mode where our controller picks the brake setting to hit the target.
