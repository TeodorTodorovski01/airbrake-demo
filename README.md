# Alasvers · Airbrake Mission Control

A live demo for guests (ministers, sponsors, judges). They choose **when the airbrakes open** and
**how far**, press LAUNCH, and watch the flight to 3,048 m drawn live in slow motion.

- Two lines overlap on the chart: grey for no airbrakes, orange for the guest's choice. The orange line bends lower once the brakes open.
- The **real airbrake on the table** moves at the same moment, driven by an Arduino and a servo.

![screenshot](docs/screenshot.png)

## Quick start
```bash
cd airbrake-demo
python3 -m venv .venv && .venv/bin/pip install marimo anywidget plotly numpy pyserial pytest
.venv/bin/marimo run app.py            # opens the app in the browser, code hidden
```
- Plug the Arduino in **before** starting the app, then pick its port under "Airbrake hardware".
- With no Arduino the app runs in "Simulation only" mode. Everything still works except the real servo.
- To edit the app as a notebook, run `.venv/bin/marimo edit app.py`.

## What is in the repo
| Path | What it does |
|---|---|
| `app.py` | marimo app: controls, live flight view, leaderboard, sensor-data charts, hardware check |
| `rocket_sim.py` | flight physics (2-D, ISA atmosphere, Mach drag, airbrake drag). **Put your rocket's numbers here** |
| `flight_widget.py`, `widget/` | the animated flight view (canvas + JS), synced to the servo clock |
| `stages.py` | finds flight stages (liftoff, engine off, apogee, chutes, landing) in logged IMU + barometer data |
| `link.py` | USB serial link to the Arduino plus the servo timeline thread |
| `firmware/airbrake/airbrake.ino` | Arduino sketch: serial commands → servo, with safety timeout |
| `data/` | 3 km reference flight with all sensors (IMU, baro, GPS), made by `tools/sim_flight.py` |
| `tests/` | physics and serial-link tests (`.venv/bin/python -m pytest -q`) |
| `docs/` | [PLAN](docs/PLAN.md), [TESTING](docs/TESTING.md), [WIRING](docs/WIRING.md), [PROTOCOL](docs/PROTOCOL.md), [DEMO_DAY](docs/DEMO_DAY.md) |

## How sim and servo stay in sync
1. On LAUNCH, Python simulates two flights to apogee: one with no brakes and one with the chosen plan. Each takes about 0.3 s.
2. The browser animates both flights with this clock: `sim time = (wall time − 3 s countdown) × speed`.
3. At the same moment a background thread in `link.py` runs the same clock. It sends the brake position to the Arduino 20 times a second.
4. The Arduino moves the servo. It closes the brakes by itself if the PC goes quiet for 1 s.

Tested so far:
- The screen clock, in headless Chrome: T+20.7 s about 44 s after the click at 0.5×, against 20.5 s expected.
- The hardware path, against a **fake Arduino** in the tests only.

**Real servo sync is not tested yet.** The bench test steps are in docs/TESTING.md.

## Default numbers (change them in `rocket_sim.py`)
- **Rocket:** 102 mm diameter, 20.2 kg at liftoff, Cesaroni M1670 motor.
- **Without airbrakes:** apogee 3,258 m, which is 210 m over the 3,048 m target.
- **Airbrakes:** 4 plates, 80 mm wide, that slide straight out of the body up to 40 mm, like CDs. A spiral cam turned 180° by the servo pushes them. Cd 1.2, 0.4 s full travel. They may open only after motor burnout, as in competition rules.
- **Example settings:**
  - Open at 1,500 m to 30 % → 3,019 m.
  - Open at 1,500 m to 40 % → 2,957 m.
  - Some setting always lands within 10 m of the target (a test checks this).

## Airbrake materials
Guests pick the material of the plates and spiral cam. It changes the rocket's mass, and with it speed, acceleration and altitude. Stability is assumed the same for every material.
Plates break when the bending stress at their root, `σ = 2 × 3·q·Cd·ext² / t²`, passes the material's strength. When that happens the plates tear off: no more brake drag and a lighter rocket. The rocket wobbles (shown as unstable) and flies higher than planned.

| Material | Plates + cam | Apogee, no brakes | Widest safe opening right after burnout |
|---|---|---|---|
| Aluminium 6061-T6 | 219 g | 3,258 m | 100 % |
| PLA (3D printed) | 117 g | 3,281 m | 64 % |
| Carbon fibre plate | 106 g | 3,283 m | 100 % |
| Steel S235 sheet (1 mm) | 436 g | 3,210 m | 79 % |

## Branding
- Team name: `TEAM` in `app.py`. Colors: `theme.css`, `widget/flight.css`.
- Sponsor band on the rocket: `BRAND` and `SLOGAN` in `app.py`.
- Official logo file: `assets/brand_logo.png`. Use only official files you have permission to use (see `assets/README.md`).
