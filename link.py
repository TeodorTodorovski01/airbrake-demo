"""USB serial link to the Arduino airbrake. Protocol in docs/PROTOCOL.md.

PC sends "B<0-100>\\n" (brake %) at about 20 Hz. Arduino answers "P<0-100>\\n" (servo position).
If the link dies mid-show the sim keeps running; it never raises into the app.
"""
import threading
import time

import serial
from serial.tools import list_ports

BAUD = 115200
SIM_ONLY = "Simulation only"


def ports():
    return [p.device for p in list_ports.comports() if p.vid is not None]   # real USB devices, any OS


class Airbrake:
    def __init__(self, port, ser=None):
        self.port = port
        self.ser = ser or serial.Serial(port, BAUD, timeout=0)
        if ser is None:
            time.sleep(2.0)       # Uno/Nano reboot when the port opens
        self.echo = None          # last servo position the Arduino reported, %
        self.echo_time = None
        self.ok = True
        self._buf = b""
        self._lock = threading.Lock()

    def send(self, frac):
        """Command brake fraction 0..1. Returns the last echoed position (%), or None."""
        pct = round(min(max(frac, 0.0), 1.0) * 100)
        try:
            with self._lock:
                self.ser.write(f"B{pct}\n".encode())
                self._read()
        except (serial.SerialException, OSError):
            self.ok = False
        return self.echo

    def _read(self):
        n = self.ser.in_waiting
        if n:
            self._buf += self.ser.read(n)
        *lines, self._buf = self._buf.split(b"\n")
        for line in lines:
            line = line.strip().decode(errors="ignore")
            if line.startswith("P") and line[1:].isdigit():
                self.echo, self.echo_time = int(line[1:]), time.monotonic()


_links = {}
last_error = ""


def get(port):
    """Open (once) and return the Airbrake on `port`, or None for sim-only / failure (see last_error)."""
    global last_error
    if not port or port == SIM_ONLY:
        return None
    link = _links.get(port)
    if link is None or not link.ok:
        try:
            link = _links[port] = Airbrake(port)
        except (serial.SerialException, OSError) as e:
            last_error = str(e)
            return None
    return link


_run = {"stop": None}


def stop():
    """Stop the running servo timeline; its thread closes the brakes as it exits."""
    if _run["stop"]:
        _run["stop"].set()


def run_flight(link, t, brake, speed, countdown=3.0, hold=2.0, rate=20.0):
    """Play the brake timeline on the real servo in a background thread, on the same clock as the
    on-screen animation: sim time = (wall time - countdown) * speed. Stops any earlier run."""
    stop()
    ev = _run["stop"] = threading.Event()
    if link is None:
        return ev
    frame_dt, end = t[1] - t[0], t[-1]

    def loop():
        t0 = time.monotonic()
        while not ev.is_set():
            ts = (time.monotonic() - t0 - countdown) * speed
            if ts > end + hold * speed:
                break
            i = min(max(int(ts / frame_dt), 0), len(brake) - 1)
            link.send(brake[i] if ts >= 0 else 0.0)
            time.sleep(1 / rate)
        link.send(0.0)            # brakes close after apogee (drogue needs a clean airframe)

    threading.Thread(target=loop, daemon=True).start()
    return ev
