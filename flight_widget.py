"""anywidget wrapper for the live flight view (widget/flight.js)."""
from pathlib import Path

import anywidget
import traitlets

_DIR = Path(__file__).parent / "widget"


class FlightWidget(anywidget.AnyWidget):
    _esm = _DIR / "flight.js"
    _css = _DIR / "flight.css"
    base = traitlets.Dict().tag(sync=True)    # rocket_sim.simulate() without brakes
    brk = traitlets.Dict().tag(sync=True)     # with the chosen brake plan
    speed = traitlets.Float(0.5).tag(sync=True)
    meta = traitlets.Dict().tag(sync=True)    # target, team, plates, max_ext_mm, servo_deg, burn, countdown, hw, ...
