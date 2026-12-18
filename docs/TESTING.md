# Testing

## Automated (about 1 min)
```bash
.venv/bin/python -m pytest -q
.venv/bin/marimo check app.py
```

`tests/test_sim.py` checks the physics:
- Motor impulse matches the certification data.
- With no brakes the rocket overshoots the target but stays subsonic.
- 0 % brakes gives the same apogee as no brakes.
- More brake, or opening earlier, always means a lower apogee.
- The brakes stay locked until burnout.
- The plate speed obeys the servo travel time.
- The predicted apogee converges to the real one.
- Some setting lands within 10 m of the target.

`tests/test_sim.py` also checks materials:
- Lighter plates fly higher.
- Closed brakes carry no stress.
- Thin PLA (1 mm) opened 100 % right after burnout tears off while aluminium holds; after that the brakes stay at 0 and the rocket ends >100 m higher than if the flaps had held. Normal 2.5 mm PLA holds.
- Thin PLA opened gently (1,500 m, 40 %) survives.

`tests/test_stages.py` checks that stage detection on the reference flight lands within 0.05 s of the true events (engine off within 0.2 s, apogee within 1 s), and that pad data finds no liftoff.

`tests/test_link.py` checks the serial link against a fake Arduino:
- Clamping and echo parsing.
- Lines split across reads.
- An unplugged port never raises an error.
- The flight timeline sends the right positions and closes the brakes at the end.

## Firmware compile
```bash
arduino-cli compile -b arduino:avr:uno firmware/airbrake     # also arduino:avr:nano
```
Last result: 4,984 bytes flash (15 %), 278 bytes RAM.

## Manual, with hardware
1. Calibrate with the spiral cam **unhooked**. Send `B0` and `B100` from the Arduino serial monitor (115200 baud, newline). Adjust `CLOSED_DEG` and `OPEN_DEG`.
2. Timeout: send `B100`, then stop sending. The servo must close by itself after 1 s.
3. In the app, open Hardware check and press "Hold for 3 s". The callout must show "Link OK" with the matching percentage.
4. Full flight at 0.25×: watch that the real plates slide out at the moment the screen shows "AIRBRAKES DEPLOYED".
5. Pull the USB cable mid-flight. The app must keep running, and the servo must close within 1 s.

## Visual check (done 2026-12-18, headless Chrome 1600×1000)
- Countdown, boost, brakes deploying and end card all render.
- No JavaScript errors.
- Sensor charts send about 0.7 MB to the browser (an earlier version sent 18.8 MB, over marimo's limit).

## Autopilot and languages (added 2026-12-18)
- `test_autopilot_hits_target_with_every_material_without_breaking_flaps`: within 5 m of 3,048 m for every material, no failure, stress ≤ 80 % of strength, flaps closed until burnout.
- `tests/test_i18n.py`: МК and EN have the same keys (Python and widget), every material and stage has a Macedonian name, number format (3,049 vs 3.049).
- Checked by hand in headless Chrome: МК UI, autopilot flight (3,049 m), thin-PLA failure scene with 3 flaps, projector mode, math section (66 formulas rendered).
