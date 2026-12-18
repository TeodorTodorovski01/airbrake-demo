# The math behind the Alasvers airbrake

**In one sentence:** we model the rocket with Newton's second law in a real atmosphere, and we model the three airbrake flaps from our CAD. Four times a second, a flight computer predicts where the rocket will peak and picks the flap opening that makes that peak exactly 3,048 m, without ever bending the flaps past a safe limit.

All numbers below come from `rocket_sim.py` (the code is the source of truth).

---

## 1. The rocket model

### State and equations of motion
The rocket flies in a vertical plane: $x$ downrange, $z$ altitude above the pad. The state is position, velocity and the direction the nose points, $\hat d$:

$$
\mathbf{s} = (t,\; x,\; z,\; v_x,\; v_z,\; \hat d)
$$

Newton's second law with thrust, drag and gravity:

$$
m(t)\,\frac{d\mathbf v}{dt} \;=\; F_T(t)\,\hat d \;-\; D\,\hat u \;-\; m(t)\,g\,\hat z
$$

where $\hat u$ is the direction of the airflow relative to the rocket.

### Motor (thrust and mass)
- Thrust $F_T(t)$: the certified thrust curve of the **Cesaroni M1670** (thrustcurve.org), burning for $t_b = 3.9$ s.
- Total impulse: $I = \int_0^{t_b} F_T\,dt = 6{,}026$ N·s.
- Mass falls as propellant burns, in proportion to the impulse delivered so far:

$$
m(t) = m_\text{dry} + m_\text{motor} - m_\text{prop}\,\frac{I(t)}{I} + m_\text{airbrake}
$$

  With aluminium flaps, the liftoff mass is 20.1 kg.

### Atmosphere (standard atmosphere on a hot day, 30 °C at 1,401 m)

$$
T(z) = T_0 - 0.0065\,z,\qquad p(z) = p_0\left(\frac{T}{T_0}\right)^{5.256},\qquad \rho = \frac{p}{R\,T},\qquad a = \sqrt{\gamma R T}
$$

with $R = 287.05$ J/(kg·K) and $\gamma = 1.4$. Gravity is corrected for site height: $g = g_0\left(\frac{R_E}{R_E + h}\right)^2$.

### Aerodynamic drag

$$
q = \tfrac12 \rho V^2,\qquad D = q\left[C_D(M)\,A_\text{body} + C_{D,b}\; n\; A_f(b)\right]
$$

- $A_\text{body} = \pi d^2/4 = 82.4$ cm² ($d = 102.4$ mm).
- $C_D(M)$ depends on Mach $M = V/a$: 0.45 at low speed, rising to 0.70 near Mach 1. Once the motor stops, $+0.08$ is added for base drag.
- The second term is the airbrake (section 2).

### Wind and weathercocking
- Wind follows a power law: $v_w(z) = 4\left(\frac{z}{10}\right)^{1/7}$ m/s.
- Drag uses the velocity relative to the air: $\mathbf V = \mathbf v - \mathbf v_w$.
- Off the rail, the nose turns into the airflow with a 0.2 s lag (a first-order filter):

$$
\hat d \leftarrow \hat d + (\hat u - \hat d)\,\frac{\Delta t}{\tau},\qquad \tau = 0.2\ \text{s}
$$

### Launch rail
While the rocket is on the 5.18 m rail (tilted 4°), only the acceleration along the rail is kept.

### Numerical integration
- Semi-implicit (symplectic) Euler with $\Delta t = 5$ ms: first $\mathbf v \leftarrow \mathbf v + \mathbf a\,\Delta t$, then $\mathbf x \leftarrow \mathbf x + \mathbf v\,\Delta t$.
- The accelerometer reading is computed as specific force: $|\mathbf a + g\hat z|/g_0$. That is why it shows 1 g on the pad and about 0 g in coast.

### Results, no airbrakes (aluminium)

| Quantity | Value |
|---|---|
| Peak speed | 269 m/s (Mach 0.78) |
| Peak acceleration | 11.2 g |
| Burnout | 3.9 s at 621 m, 265 m/s |
| Air pressure on the flaps at burnout | $q$ = 33.1 kPa |
| Apogee | **3,277 m** at 26.2 s, which is **229 m too high** |

---

## 2. The airbrake (team CAD "MSRT Airbrake v2")

Three curved flaps, each a ring sector covering $\theta = 90°$, lie flat inside the airframe. A cam plate with three spiral slots, turned by the servo, pushes them straight out through slots in the tube wall.

### Geometry
- The spiral is Archimedean, so travel is linear in cam angle:

$$
e(\varphi) = e_\text{max}\,\frac{\varphi}{100°},\qquad b = \frac{e}{e_\text{max}} \in [0, 1],\qquad e_\text{max} = 20\ \text{mm}
$$

- Exposed area of one flap: the ring sector between the tube radius $r$ and $r + e$:

$$
A_f(b) = \frac{\theta}{2}\left[(r + b\,e_\text{max})^2 - r^2\right]
$$

  All three flaps fully out give $3A_f(1) = 57.7$ cm². That is 70 % of the rocket's own cross-section.
- Flap drag coefficient: $C_{D,b} = 1.2$, a flat plate across the flow. At burnout, full flaps add about 229 N of drag, against about 150 N for the whole rocket body.

### Rules and limits
- The flaps may open only after burnout ($t > t_b$), as competition rules require.
- Servo speed limit: closed to fully open takes 0.4 s, so $\left|\frac{db}{dt}\right| \le 2.5\ \text{s}^{-1}$.

### Strength: when do the flaps break?
Each flap sticks out by $e$ and acts as a cantilever beam clamped at the tube wall. Air pressure loads it with:

$$
F = q\,C_{D,b}\,A_f(b),\qquad M = F\,\frac{e}{2},\qquad \sigma = K_t\,\frac{6M}{w\,t^2}
$$

- $w = r\theta = 80.4$ mm is the flap width at the wall.
- $t$ is the plate thickness.
- $K_t = 2$ is the stress concentration at the slot corner.

If $\sigma$ exceeds the material's strength, the flaps tear off. From then on the airbrake gives zero drag and the rocket is lighter by $m_\text{flaps} = \rho_\text{mat}\, n\, w\, L\, t$, so it climbs higher than planned.

| Material | Thickness | Strength | Flaps + cam | Apogee, no brakes |
|---|---|---|---|---|
| Aluminium 6061-T6 | 2.0 mm | 240 MPa | 133 g | 3,277 m |
| PLA, 3D printed | 2.5 mm | 25 MPa | 67 g | 3,292 m |
| Carbon fibre | 1.5 mm | 450 MPa | 69 g | 3,291 m |
| Steel S235 sheet | 1.0 mm | 235 MPa | 311 g | 3,238 m |
| PLA thin | 1.0 mm | 25 MPa | 49 g | 3,296 m |

Lighter flaps mean a lighter rocket, which flies higher and needs more braking. Only the thin PLA flaps break: above 48 % opening right after burnout.

---

## 3. Apogee prediction

From the current state $\mathbf s$, the flight computer runs the same model forward at a coarser step ($\Delta t = 20$–50 ms). It holds the flap opening $b$ constant until the vertical speed reaches zero:

$$
h_\text{pred}(b) = z\big|_{v_z = 0}\quad\text{starting from } \mathbf s\text{, flaps fixed at } b
$$

One prediction takes about 1 ms. Prediction runs every 0.25 s and every time the flaps move. This number is the "PREDICTED APOGEE" on the screen.

## 4. The autopilot (control algorithm)

**Goal:** choose $b$ so that $h_\text{pred}(b) = h_\text{target} = 3{,}048$ m.

**Key property:** more flap means more drag, which means a lower apogee, so $h_\text{pred}(b)$ falls steadily as $b$ grows. That means exactly one answer exists, and **bisection** is guaranteed to find it.

At each control step (4 Hz, after burnout):

1. **Safety cap.** Find the largest opening that keeps the flaps at or below 80 % of their strength at the current air pressure $q$:

$$
b_\text{max} = \max\{\,b : \sigma(q, b) \le 0.8\,\sigma_\text{allow}\,\}\qquad\text{(bisection, 12 steps)}
$$

2. **Is braking needed?** If $h_\text{pred}(0) \le h_\text{target}$, then $b^* = 0$.

3. **Otherwise solve** $h_\text{pred}(b) = h_\text{target}$ on $[0, b_\text{max}]$ with 7 bisection steps. That gives a resolution of $1/2^7 \approx 0.8\,\%$ of opening:

$$
b^* = \text{bisect}\big(h_\text{pred}(b) - h_\text{target},\; [0,\, b_\text{max}]\big)
$$

4. **Command** $b^*$ to the servo, limited to 2.5 s⁻¹ as above.

This is **model-predictive control** (predict, decide, repeat): every 0.25 s it plans again from the latest state. Errors (wind, model mistakes) are therefore corrected on the next step and don't build up. Near apogee the controller opens further, because the flaps have less and less effect as the speed drops.

**Result in the simulation:** apogee is **3,048.7 m with every material** (error under 1 m), the flaps never break, and the average opening is 37 %. The demo reaches the same goal by hand-picked settings too, such as 1,200 m at 50 % (3,041 m), but only after several tries.

> **Honest note:** in the demo the controller knows the exact state of the rocket. On the real rocket, the state comes from the sensors (barometer and IMU, fused with a Kalman filter), so the real error will be larger than 1 m.

---

## 5. Flight stages found from the sensors (`stages.py`)

| Stage | Rule |
|---|---|
| Liftoff | acceleration along the axis > 2 g for 50 ms |
| Engine off | smoothed acceleration becomes negative (drag only) |
| Apogee | peak of the smoothed barometer altitude |
| Drogue / main chute | pressure-rate spike > 5,000 Pa/s (ejection charge) |
| Landing | high-g spike > 5 g |

Barometric altitude: $h = \frac{T_0}{L}\left[1 - \left(\frac{p}{p_0}\right)^{1/5.256}\right]$. It reads about 5 % low on a 30 °C day, because the formula assumes 15 °C.

## 6. Hardware sync

- **Shared clock:** $t_\text{sim} = (t_\text{wall} - 3\ \text{s}) \times \text{playback speed}$. The screen and the servo both follow it.
- **Link:** the PC sends `B<percent>` at 20 Hz; the Arduino answers `P<percent>`.
- **Watchdog:** if no command arrives for 1 s, the Arduino closes the flaps.
- **Servo angle:** $\varphi = 100° \cdot b$.

---

## 7. Assumptions and limits

- 2-D flight, with stability assumed the same for every material and flap opening.
- The $C_D(M)$ table and the flap $C_{D,b} = 1.2$ are textbook estimates. They should be replaced with OpenRocket or CFD values and flight data.
- The material strengths are typical values. 3D-printed parts depend heavily on how they were printed.
- The demo's reference flight data is simulated with realistic sensor noise; it is not from a real flight.

## 8. Likely questions and short answers

- **"Why not just use a smaller motor?"** Motors come in fixed sizes, and weather changes the apogee by hundreds of metres. Airbrakes trim the height in flight.
- **"How does it know when to brake?"** Four times a second it predicts the peak height with the physics model and solves for the flap opening that hits the target.
- **"What if a flap breaks?"** The model checks the bending stress, and the autopilot never goes above 80 % of the material's strength.
- **"Is it legal?"** Yes. The flaps open only after the motor burns out, as the competition rules require.
- **"How accurate is it?"** In simulation, under 1 m. On the real rocket it depends on the sensors; that is our next step.
