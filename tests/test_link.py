import time

import serial

import link


class FakeArduino:
    """Speaks the firmware protocol: B<pct> -> P<pos>, servo jumps straight to target."""

    def __init__(self, broken=False):
        self.out, self.pos, self.broken, self.sent = b"", 0, broken, []

    def write(self, data):
        if self.broken:
            raise serial.SerialException("unplugged")
        for line in data.decode().split("\n"):
            if line.startswith("B"):
                self.sent.append(int(line[1:]))
                self.out += f"P{self.pos}\n".encode()
                self.pos = int(line[1:])

    @property
    def in_waiting(self):
        return len(self.out)

    def read(self, n):
        chunk, self.out = self.out[:n], self.out[n:]
        return chunk


def test_send_clamps_and_parses_echo():
    fake = FakeArduino()
    ab = link.Airbrake("fake", ser=fake)
    ab.send(0.42)
    assert ab.send(1.7) == 42           # echo is the position before this command
    ab.send(-1)
    assert fake.sent == [42, 100, 0] and ab.echo == 100


def test_split_lines_are_buffered():
    fake = FakeArduino()
    ab = link.Airbrake("fake", ser=fake)
    fake.out = b"P1"
    ab._read()
    assert ab.echo is None
    fake.out = b"7\nREADY airbrake v1\n"
    ab._read()
    assert ab.echo == 17


def test_unplugged_never_raises():
    ab = link.Airbrake("fake", ser=FakeArduino(broken=True))
    assert ab.send(0.5) is None and ab.ok is False


def test_sim_only_returns_none():
    assert link.get(link.SIM_ONLY) is None and link.get("") is None


def test_run_flight_follows_timeline_and_closes():
    fake = FakeArduino()
    ab = link.Airbrake("fake", ser=fake)
    t = [i * 0.05 for i in range(21)]                # 1 s of sim
    brake = [0.0] * 10 + [0.8] * 11
    stop = link.run_flight(ab, t, brake, speed=2.0, countdown=0.2, hold=0.1, rate=50)
    time.sleep(1.2)
    assert stop is link._run["stop"]
    assert 0 in fake.sent[:3] and 80 in fake.sent and fake.sent[-1] == 0


def test_stop_closes_brakes():
    fake = FakeArduino()
    ab = link.Airbrake("fake", ser=fake)
    link.run_flight(ab, [i * 0.05 for i in range(200)], [0.9] * 200, speed=1.0, countdown=0.0, rate=50)
    time.sleep(0.3)
    link.stop()
    time.sleep(0.2)
    assert 90 in fake.sent and fake.sent[-1] == 0
