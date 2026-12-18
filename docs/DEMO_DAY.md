# Demo day checklist

## The day before
- [ ] `git pull`, then run `.venv/bin/python -m pytest -q` on the demo laptop. Everything must pass.
- [ ] Do a full rehearsal on the **same laptop + projector**, offline (Wi-Fi off). The app needs no internet.
- [ ] Screen-record one good flight as a fallback video, in case the hardware fails.
- [ ] Charge the servo battery. Bring a spare servo and USB cable.

## Setup (15 min before)
1. Servo supply on. Arm switch OFF. Arduino on USB.
2. `cd airbrake-demo && .venv/bin/marimo run app.py`
3. Browser full screen (F11), zoom so the flight view fits the screen (about 80–90 % at 1080p).
4. Hardware: pick the Arduino port. Open Hardware check and press "Hold for 3 s". It must show "Link OK".
5. Arm switch ON. Do one test launch at 1×.

## Script for guests (about 1 min per guest)
1. "Our rocket is too powerful. Without airbrakes it flies 210 m past the 3,048 m target."
2. Type the guest's name as Flight director. Let them pick **altitude** and **opening %**.
3. Use Slow-mo 0.25× or 0.5× so they can follow the flight and watch the real plates slide out.
4. When the result card shows, open the 🏆 Leaderboard: "you are 2nd closest today!"
5. For drama, let a guest pick **PLA thin (1 mm)** and open 100 % right after burnout: the plates tear off and the rocket goes unstable. Then show that aluminium survives the same setting.
6. Good settings to suggest: open at 1,200 m to 50 % (3,041 m), or at 1,800 m to 90 % (3,063 m).
7. Finale: switch on **🤖 Autopilot** and launch. "This is what our flight computer does: 3,048.7 m, under 1 m off." Then open **📐 Math** if anyone asks how.
8. On a TV or projector, press **⛶** on the flight view for projector mode; Esc leaves it.

## If something breaks
- **Don't touch the controls mid-flight.** It resets the view and pulls the plates back in.
- **No port listed on Linux:** run `sudo usermod -aG dialout $USER`, then log out and back in.
- **Servo doesn't move:** check the arm switch and the supply. Then use Hardware check. If still dead, pick "Simulation only" and carry on.
- **App frozen:** Ctrl+C in the terminal and start it again. The leaderboard resets.
- **Laptop dies:** play the fallback video.
