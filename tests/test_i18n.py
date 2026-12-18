import re
from pathlib import Path

import i18n
import rocket_sim as rs
import stages


def test_python_languages_have_same_keys():
    assert i18n.TXT["en"].keys() == i18n.TXT["mk"].keys()


def test_every_material_and_stage_has_a_macedonian_name():
    assert set(rs.MATERIALS) <= set(i18n.MATERIAL)
    assert set(re.findall(r'stage="([^"]+)"', Path(stages.__file__).read_text())) <= set(i18n.STAGE)


def test_widget_languages_have_same_keys():
    js = Path(__file__).parents[1].joinpath("widget/flight.js").read_text()
    en, mk = js[js.index("  en: {"):js.index("  mk: {")], js[js.index("  mk: {"):js.index("};", js.index("  mk: {"))]
    keys = lambda block: set(re.findall(r"(\w+): [\"`(]", block))
    assert keys(en) == keys(mk) and len(keys(en)) > 40


def test_number_format():
    assert i18n.num(3048.7, "en") == "3,049" and i18n.num(3048.7, "mk") == "3.049"
