# Serial protocol (PC ↔ Arduino)

Settings: 115200 baud, ASCII, one command per line (`\n`; `\r\n` also works).

| Direction | Message | Meaning |
|---|---|---|
| PC → Arduino | `B<0-100>` | Set the brake opening in %. Values outside 0–100 are clamped. |
| PC → Arduino | `?` | Ping |
| Arduino → PC | `P<0-100>` | Servo position in %, sent after every `B` command |
| Arduino → PC | `READY airbrake v1` | Sent at boot and as the answer to `?` |

Rules:
- **Rate:** the PC sends `B` at about 20 Hz during a flight. That stream is also the heartbeat.
- **Timeout:** if no `B` arrives for 1000 ms, the Arduino moves to 0 % (closed).
- **Speed limit:** the Arduino never moves faster than `MAX_PCT_PER_S`, 250 %/s. That is closed to open in 0.4 s, the same as `BRAKE_TRAVEL_S` in the sim.
- **Echo:** `P` is the position the Arduino is commanding, not a measurement. Hobby servos have no feedback. If you need real feedback, add a potentiometer on an analog pin and report that instead.
- **Reset on connect:** opening the port resets an Uno or Nano. `link.py` waits 2 s after opening.
