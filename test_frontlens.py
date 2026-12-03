"""인계서 5장 테스트 항목.  실행: python -m pytest -q"""
import io
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src import blind_comparison as bc
from src import team_analysis as ta
from src.data_processing import (DataError, innings_to_outs, load_hitters, load_pitchers,
                                 outs_to_innings_text, team_summary)

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def data():
    return load_hitters(), load_pitchers()


# 1. CSV 로딩
def test_csv_loads(data):
    h, p = data
    assert len(h) == 795 and len(p) == 481
    assert h["소속"].nunique() == 50


def test_original_csv_untouched(data):
    raw = pd.read_csv(ROOT / "data" / "pitchers.csv")
    assert (raw["이름"] == " 정가람").any()       # 원본 공백 그대로
    assert "아웃" not in raw.columns


# 2. 대학 선택 시 해당 대학만
def test_team_filter(data):
    h, _ = data
    df = ta.team_players(h, "연세대")
    assert set(df["소속"]) == {"연세대"} and len(df) == (h["소속"] == "연세대").sum()


# 3. 팀 집계 정확성
def test_team_aggregation(data):
    h, p = data
    t = team_summary(h, p).set_index("소속")
    y = h[h["소속"] == "연세대"]
    assert t.loc["연세대", "팀_타점"] == y["타점"].sum()
    assert t.loc["연세대", "상위3_타점"] == y["타점"].nlargest(3).sum()
    assert t.loc["연세대", "투수수"] == (p["소속"] == "연세대").sum()
    r = ta.concentration(h, "연세대")
    assert r["rbi_share"] == pytest.approx(y["타점"].nlargest(3).sum() / y["타점"].sum() * 100)


def test_zero_rbi_team_not_computed():
    h = pd.DataFrame({"이름": ["a", "b"], "소속": ["X", "X"], "연도": 2026, "타점": [0, 0], "득점": [0, 1],
                      "타석": [1, 1], "선수키": ["a", "b"]})
    p = pd.DataFrame({"이름": [], "소속": []})
    assert np.isnan(ta.concentration(h, "X")["rbi_share"])
    assert np.isnan(team_summary(h, p).loc[0, "상위3_타점_집중도"])


# 5. 타수 0 오류 없음
def test_zero_ab(data):
    h, _ = data
    z = h[h["타수"] == 0]
    assert len(z) == 5 and z["타율_계산"].isna().all()
    assert np.isfinite(h.loc[h["타수"] > 0, "타율_계산"]).all()


# 6. 이닝 처리
@pytest.mark.parametrize("ip,outs", [(48.1, 145), (48.2, 146), (48, 144), (0.2, 2), (78.1, 235), (1.1, 4)])
def test_innings(ip, outs):
    assert innings_to_outs(ip) == outs


def test_innings_invalid():
    with pytest.raises(ValueError):
        innings_to_outs(3.5)


def test_innings_text():
    assert outs_to_innings_text(145) == "48⅓"


def test_era_not_overwritten(data):
    _, p = data
    raw = pd.read_csv(ROOT / "data" / "pitchers.csv")
    assert (p["평균자책점"].values == raw["평균자책점"].values).all()
    assert (p["WHIP"].values == raw["WHIP"].values).all()


# 7·8. 블라인드: 이름·소속 미노출, 공개 시 표시
def test_blind_table_hides_identity(data):
    h, _ = data
    b = bc.assign_anon_ids(h, "H", seed=1)
    sel = b.iloc[:3]
    hidden = bc.blind_table(sel, bc.HITTER_ITEMS, reveal=False)
    text = hidden.to_string() + " ".join(hidden.columns) + " ".join(hidden.index)
    for name, team in zip(sel["이름"], sel["소속"]):
        assert name not in text and team not in text
    shown = bc.blind_table(sel, bc.HITTER_ITEMS, reveal=True)
    assert list(shown.loc["이름"]) == list(sel["이름"])


def test_anon_ids_unique_and_stable(data):
    h, _ = data
    a, b = bc.assign_anon_ids(h, "H", 7), bc.assign_anon_ids(h, "H", 7)
    assert a["익명번호"].is_unique and (a["익명번호"] == b["익명번호"]).all()
    assert not (bc.assign_anon_ids(h, "H", 8)["익명번호"] == a["익명번호"]).all()


def test_percentile_direction(data):
    _, p = data
    pool = bc.eligible(p, "투수", 30)
    pct = bc.percentiles(pool, bc.PITCHER_RADAR)
    best = pool["평균자책점"].idxmin()
    assert pct.loc[best, "평균자책점"] == pct["평균자책점"].max()


# 9. 데이터 없음 / 열 누락 안내
def test_missing_file():
    with pytest.raises(DataError):
        load_hitters(ROOT / "data" / "없는파일.csv")


def test_missing_columns():
    with pytest.raises(DataError, match="필요한 열"):
        load_hitters(io.BytesIO("이름,소속\n가,나\n".encode()))


def test_cp949_and_alias():
    csv = "선수명,팀,시즌,G,AB,H,RBI,R\n홍길동,가나대,2026,3,0,0,0,0\n".encode("cp949")
    h = load_hitters(io.BytesIO(csv))
    assert h.loc[0, "이름"] == "홍길동" and np.isnan(h.loc[0, "타율_계산"])
