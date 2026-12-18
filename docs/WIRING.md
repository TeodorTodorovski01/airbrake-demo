# Wiring

```
 Laptop ──USB──► Arduino Uno/Nano
                   D9  ───────────────► servo SIGNAL (orange/yellow)
                   GND ──────┬────────► servo GND (brown/black)
                   D2  ──┐   │
                         └─[ARM switch]─ GND      (optional, set REQUIRE_ARM = true)
                             │
 5–6 V supply (≥ 2 A) ─ + ───┼────────► servo + (red)
                       ─ − ──┘   (common ground with the Arduino!)
```

- **Do not power the servo from the Arduino 5 V pin.** A loaded servo pulls 1–2 A and resets the board. Use a separate 5–6 V supply, such as a UBEC or a 2S LiPo with a regulator.
- **Ground:** the servo supply ground and the Arduino ground must be connected. Without that, the signal has no reference.
- **Capacitor:** a 470–1000 µF capacitor across the servo supply, close to the servo, stops brown-outs.
- **First power-up:** set `CLOSED_DEG` and `OPEN_DEG` with the spiral cam **unhooked**. Otherwise the servo can drive the plates into their end stops and strip its gears.
- **Arm switch:** with `REQUIRE_ARM = true`, the brakes move only while D2 is shorted to GND. Use it on the table so curious hands are safe.
- **LED:** the built-in LED is on whenever the brakes are open.
