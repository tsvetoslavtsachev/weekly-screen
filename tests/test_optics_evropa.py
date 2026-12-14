"""ПРОЛЕТР4С2П1 (14.12.2026): плочка 14 „Голямата Европа“ на стъклото и в оптиката.

Светлините за 11.12.2026 са истинският файл (13 плочки); плочка 14 се добавя тук от живите файлове на
таблото на петте (eu5-macro-dashboard), във формата, който m_ilu пише: членовете са страните, във всеки
лещите (`lenses`) и лупата. Цветът не се проверява тук (той е на m_ilu); проверява се пътят до улицата.
"""
import json
import re
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import build_glass as bg  # noqa: E402
import build_optics as bo  # noqa: E402
import optics_catalog as oc  # noqa: E402
import verify_optics as vo  # noqa: E402

WEEK = "2026-12-11"
EU5 = oc.P / "macro/eu5-macro-dashboard/output/api"
NAMES = {"de": "Германия", "fr": "Франция", "it": "Италия", "es": "Испания", "uk": "Великобритания"}


def country(c):
    st = json.loads((EU5 / c / "macro_state.json").read_text(encoding="utf-8"))
    sd = json.loads((EU5 / c / "series_data.json").read_text(encoding="utf-8"))
    lenses = [{"name": f"Леща {k}", "series": f"lens_{k}", "value": v.get("score"), "z_own": v.get("health_z"),
               "state": "spokoyno", "as_of": None, "age_days": None} for k, v in st["lenses"].items()]
    lupa = [{"series": sid, "name": s["meta"].get("name_bg"), "lens": s["meta"].get("lens"),
             "value": s["latest"].get("value"), "z_own": s["latest"].get("z_raw"), "z_from": "z_raw",
             "as_of": (s["latest"].get("date") or "")[:10], "state": "spokoyno"}
            for sid, s in sorted(sd["series"].items())]
    return {"name": NAMES[c], "series": f"eu5_{c}", "country": c, "source": str(EU5 / c / "macro_state.json"),
            "unit": "сбор 0-100", "value": st["executive_summary"]["composite_score"], "prev": None,
            "change": None, "change_kind": None, "z_week": None, "cadence": "snapshot", "state": "spokoyno",
            "why": "светят 0 от 7 живи", "as_of": "2026-11-01", "age_days": 11, "lenses": lenses,
            "lupa": {"series": lupa, "total": len(lupa)}}


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    p = bg.LIGHTS_DIR / f"ilu_lights_{WEEK}.json"
    if not p.exists() or not (EU5 / "de" / "macro_state.json").exists():
        pytest.skip("няма светлините за 11.12 или таблото на петте")
    d = json.loads(p.read_text(encoding="utf-8"))
    d["tiles"] = [t for t in d["tiles"] if t["id"] != 14]
    ms = [country(c) for c in NAMES]
    d["tiles"].append({"id": 14, "row": "ikonomika", "name": "Голямата Европа", "state": "spokoyno",
                       "state_bg": "спокойно", "color_rule": "max", "color_why": "най-силният член (плочката е един уред)",
                       "counts": {"total": 5, "live": 5, "krayno": 0, "neobichayno": 0, "spokoyno": 5, "sivo": 0},
                       "share_lit": 0.0, "strongest": None, "as_of_newest": "2026-11-01", "as_of_oldest": "2026-07-01",
                       "age_days": 11, "grey_members": [], "notes": [],
                       "text_line": "14. Голямата Европа: спокойно; данни към 2026-11-01, 11 дни.", "members": ms})
    d["text"] = [t["text_line"] for t in d["tiles"]]
    out = tmp_path_factory.mktemp("evropa")
    lp = out / f"ilu_lights_{WEEK}.json"
    lp.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    rc = bg.build(WEEK, lp, out)
    return out, d, rc


def test_glass_builds_and_has_door_14(built):
    out, d, rc = built
    assert rc == 0
    html = (out / "staklo" / f"{WEEK}.html").read_text(encoding="utf-8")
    doors = re.findall(rf'href="\.\./optika/{WEEK}/t(\d+)\.html" data-optics-door', html)
    assert sorted(map(int, doors)) == list(range(1, 15))


def test_g1_tile14_reaches_a_street_in_three(built):
    out, d, _ = built
    bad, rows = vo.g1(out, WEEK, d)
    assert [b for b in bad if "плочка 14" in b] == []
    r14 = next(r for r in rows if r[0] == 14)
    assert r14[3] is not None and r14[3] <= 3


def test_country_page_doors_and_streets(built):
    out, _, _ = built
    od = out / "optika" / WEEK
    de = (od / "t14-eu5_de.html").read_text(encoding="utf-8")
    es = (od / "t14-eu5_es.html").read_text(encoding="utf-8")
    assert 'data-hop="3"' in de and "DE_HICP" not in re.sub(r"<[^>]+>", "", de)  # имената, не кодовете
    assert "Досието на Германия" in de and "Таблото на петте" in de
    assert "Досието" not in es and "Таблото на петте" in es
    assert any(f.name.startswith("ul-") for f in od.iterdir())


def test_catalog_doors_exist():
    assert oc.TILES[14]["first"] == ["de_dos", "fr_dos", "it_dos", "uk_dos"]
    assert oc.member_instruments(14, {"country": "es"}) == ["eu5_dash"]
    assert oc.member_instruments(14, {"country": "uk"}) == ["uk_dos", "eu5_dash"]
    for k in ("eu5_dash", "de_dos", "fr_dos", "it_dos", "uk_dos"):
        u = oc.U[k]
        assert u["kind"] == "cmd" and Path(u["cwd"]).is_dir() and Path(u["script"]).exists(), k


def test_series_path_for_the_five():
    assert bo._sdata_path("de") == oc.P / "macro/eu5-macro-dashboard/output/api/de/series_data.json"
    assert bo._sdata_path("us") == oc.P / "macro/us-macro-dashboard/output/api/series_data.json"
