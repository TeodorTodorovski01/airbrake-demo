"""UI text in Macedonian (mk) and English (en). The flight widget has its own strings in widget/flight.js."""


def num(v, lang, d=0):
    """3048.7 -> '3,049' (en) or '3.049' (mk)."""
    s = f"{v:,.{d}f}"
    return s.translate(str.maketrans(",.", ".,")) if lang == "mk" else s


MATERIAL = {   # rocket_sim.MATERIALS key -> (mk name, mk note)
    "Aluminium 6061-T6": ("Алуминиум 6061-T6", "машински обработен, јак, средна тежина"),
    "PLA (3D printed)": ("PLA (3D печатен)", "лесен и евтин, слаб меѓу печатените слоеви"),
    "Carbon fibre plate": ("Плоча од јаглеродни влакна", "лесна и многу јака, скапа"),
    "Steel S235 sheet": ("Челичен лим S235", "тежок тенок лим"),
    "PLA thin (1 mm)": ("PLA тенок (1 mm)", "печатен тенко за помала тежина, се крши при голема брзина"),
}

STAGE = {   # stages.py names -> mk
    "Liftoff": "Полетување", "Max acceleration": "Максимално забрзување",
    "Engine off (burnout)": "Моторот исклучен", "Apogee": "Апогеј", "Drogue chute": "Мал падобран",
    "Main chute": "Главен падобран", "Landing": "Слетување",
}


def material(name, lang):
    return MATERIAL[name][0] if lang == "mk" and name in MATERIAL else name


def note(name, note_en, lang):
    return MATERIAL[name][1] if lang == "mk" and name in MATERIAL else note_en


def stage(name, lang):
    return STAGE.get(name, name) if lang == "mk" else name


TXT = {
    "en": dict(
        kicker="{team} ROCKETRY · AIRBRAKE MISSION CONTROL",
        h1="Can you stop the rocket at exactly <span>{target} m</span>?",
        hero="Without help our rocket flies past the {target} m target. Pick the altitude where the {n} airbrake "
             "flaps slide out and how far, then launch. The real airbrake on the table moves at the same moment "
             "as the simulation.",
        deploy_alt="Open the airbrakes at (m)", amount="How far they open (%)", playback="Playback",
        speeds=["Real time (1×)", "Slow (0.5×)", "Slow-mo (0.25×)"], hardware="Airbrake hardware",
        pilot="Flight director", pilot_ph="e.g. Minister", material="Airbrake material",
        auto="🤖 Autopilot: the flight computer flies the airbrakes", launch="🚀  LAUNCH",
        no_flights="No flights yet.", flight="Flight", autopilot="🤖 Autopilot", auto_cell="auto",
        col_name="Flight director", col_open="Open at (m)", col_pct="Opening (%)", col_mat="Material",
        col_brakes="Airbrakes", torn="TORN OFF", ok="OK", col_apogee="Apogee (m)", col_miss="Miss (m)",
        acc_board="🏆 Leaderboard: closest to {target} m", acc_data="📈 Sensor data from a 3 km flight",
        acc_params="🚀 Rocket and airbrake parameters", acc_hw="🔧 Hardware check", acc_math="📐 The math: rocket model, airbrakes, autopilot",
        data_intro="A full 3 km reference flight with realistic sensor noise (see `tools/sim_flight.py`). "
                   "This is the kind of data our flight computer logs and the airbrake software must handle.",
        data_stages="**Flight stages found from the sensors alone** (IMU + barometer, `stages.py`), checked against "
                    "the true events. The barometer reads ~5 % low because the standard-atmosphere formula assumes "
                    "15 °C and this flight is on a 30 °C day.",
        st_stage="Stage", st_det="Detected (s)", st_true="True (s)", st_err="Error (s)", st_balt="Baro altitude (m)",
        st_talt="True altitude (m)", st_info="How / extra",
        time_axis="time from ignition (s)", f_alt="Altitude: truth vs barometer vs GPS, with detected stages",
        y_alt="m above pad", tr_true="true altitude", tr_baro="barometer (MS5611)", tr_gps="GPS (u-blox M9N)",
        f_acc="Acceleration along the rocket", tr_lowg="low-g IMU (±16 g)", tr_highg="high-g (±200 g)",
        f_gyro="Rotation rate (gyro)", roll="roll", pitch="pitch", yaw="yaw",
        hw_test="Test opening (%)", hw_btn="Hold for 3 s, then close",
        hw_none="**No airbrake connected** ({port}). Plug in the Arduino and restart the app. Ports found: {ports}.",
        hw_none_ports="none", hw_err=" Last error: `{err}`",
        hw_echo="Commanded **{pct} %**, Arduino reports **{echo} %**. ", hw_ok="Link OK ✅",
        hw_bad="No answer from the Arduino ❌", hw_idle="Airbrake on **{port}**. Press the button to test the servo.",
        params="""
| Rocket | | Airbrakes | |
|---|---|---|---|
| Airframe | {diam} mm | Sliding flaps | {n} × {width} mm wide |
| Liftoff mass | {mass} kg | Drag coefficient | {cd} |
| Motor | Cesaroni M1670, {impulse} Ns | Max travel | {ext} mm (spiral cam, {deg}° servo) |
| Peak speed | {vmax} m/s (Mach {mach}) | Full travel | {travel} s |
| Burnout | {burn} s at {balt} m | Allowed | only after burnout |
| Apogee, no brakes | {apogee} m at {apt} s | Target | {target} m |

**Airbrake materials** (flaps + spiral cam; stability assumed the same for all).
"Safe opening" = widest opening that survives the air pressure right after burnout, the hardest moment.

| Material | Flaps + cam | Flap thickness | Strength | Apogee, no brakes | Safe opening after burnout | Note |
|---|---|---|---|---|---|---|
{rows}

Edit `rocket_sim.py` to put in your own rocket (numbers from OpenRocket).
""",
    ),
    "mk": dict(
        kicker="{team} РАКЕТАРСТВО · КОНТРОЛА НА МИСИЈАТА",
        h1="Можете ли да ја запрете ракетата на точно <span>{target} m</span>?",
        hero="Без помош, нашата ракета ја прелетува целта од {target} m. Изберете на која висина {n}-те клапни на "
             "воздушните кочници излегуваат и колку, па лансирајте. Вистинската кочница на масата се движи во "
             "истиот миг како и симулацијата.",
        deploy_alt="Отвори ги кочниците на (m)", amount="Колку да се отворат (%)", playback="Брзина на приказ",
        speeds=["Реално време (1×)", "Забавено (0.5×)", "Многу забавено (0.25×)"], hardware="Хардвер за кочниците",
        pilot="Директор на летот", pilot_ph="пр. Министер", material="Материјал на кочниците",
        auto="🤖 Автопилот: компјутерот за лет ги управува кочниците", launch="🚀  ЛАНСИРАЈ",
        no_flights="Сè уште нема летови.", flight="Лет", autopilot="🤖 Автопилот", auto_cell="авто",
        col_name="Директор на летот", col_open="Отворени на (m)", col_pct="Отвореност (%)", col_mat="Материјал",
        col_brakes="Кочници", torn="ОТКИНАТИ", ok="ОК", col_apogee="Апогеј (m)", col_miss="Промашување (m)",
        acc_board="🏆 Табела: најблиску до {target} m", acc_data="📈 Податоци од сензорите за лет до 3 km",
        acc_params="🚀 Параметри на ракетата и кочниците", acc_hw="🔧 Проверка на хардверот", acc_math="📐 Математиката: модел на ракетата, кочници, автопилот",
        data_intro="Цел референтен лет до 3 km со реален шум на сензорите (види `tools/sim_flight.py`). Ваквите "
                   "податоци ги снима нашиот компјутер за лет и со нив мора да работи софтверот за кочниците.",
        data_stages="**Фазите на летот пронајдени само од сензорите** (IMU + барометар, `stages.py`), споредени со "
                    "вистинските настани. Барометарот покажува ~5 % помалку бидејќи формулата за стандардна "
                    "атмосфера претпоставува 15 °C, а овој лет е на ден од 30 °C.",
        st_stage="Фаза", st_det="Пронајдено (s)", st_true="Вистинско (s)", st_err="Грешка (s)",
        st_balt="Висина од барометар (m)", st_talt="Вистинска висина (m)", st_info="Како / дополнително",
        time_axis="време од палење (s)", f_alt="Висина: вистинска, барометар и GPS, со пронајдените фази",
        y_alt="m над рампата", tr_true="вистинска висина", tr_baro="барометар (MS5611)", tr_gps="GPS (u-blox M9N)",
        f_acc="Забрзување по должината на ракетата", tr_lowg="IMU за мали g (±16 g)", tr_highg="за големи g (±200 g)",
        f_gyro="Брзина на ротација (жироскоп)", roll="вртење", pitch="наклон", yaw="скршнување",
        hw_test="Пробно отворање (%)", hw_btn="Држи 3 s, па затвори",
        hw_none="**Нема поврзана кочница** ({port}). Приклучете го Arduino-то и рестартирајте ја апликацијата. "
                "Пронајдени порти: {ports}.",
        hw_none_ports="нема", hw_err=" Последна грешка: `{err}`",
        hw_echo="Наредено **{pct} %**, Arduino јавува **{echo} %**. ", hw_ok="Врската работи ✅",
        hw_bad="Нема одговор од Arduino ❌", hw_idle="Кочница на **{port}**. Притиснете го копчето за проба на серво моторот.",
        params="""
| Ракета | | Воздушни кочници | |
|---|---|---|---|
| Труп | {diam} mm | Лизгачки клапни | {n} × {width} mm широки |
| Маса при полетување | {mass} kg | Коефициент на отпор | {cd} |
| Мотор | Cesaroni M1670, {impulse} Ns | Максимален излез | {ext} mm (спирален диск, серво {deg}°) |
| Максимална брзина | {vmax} m/s (Мах {mach}) | Целосно отворање | {travel} s |
| Гаснење на моторот | {burn} s на {balt} m | Дозволено | само по гаснење на моторот |
| Апогеј без кочници | {apogee} m на {apt} s | Цел | {target} m |

**Материјали за кочниците** (клапни + спирален диск; стабилноста е иста за сите).
„Безбедно отворање“ = најголемото отворање што го издржува притисокот на воздухот веднаш по гаснењето на моторот, најтешкиот момент.

| Материјал | Клапни + диск | Дебелина | Јачина | Апогеј без кочници | Безбедно отворање по гаснење | Забелешка |
|---|---|---|---|---|---|---|
{rows}

Сменете го `rocket_sim.py` за да ја внесете вашата ракета (бројки од OpenRocket).
""",
    ),
}
