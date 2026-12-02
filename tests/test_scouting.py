"""기능 4. 포지션별 후보 탐색 (A안 확장) 테스트."""
import numpy as np
import pytest

from src import scouting as sc
from src.data_processing import load_hitters, load_pitchers


@pytest.fixture(scope="module")
def data():
    return load_hitters(), load_pitchers()


def test_position_filter_includes_multi(data):
    h, _ = data
    pool = sc.filter_pool(h, "타자", "SS", 1)
    assert len(pool) > 0 and pool["포지션목록"].map(lambda p: "SS" in p).all()
    assert (pool["포지션"] == "3B, SS").any()          # 여러 포지션 선수도 포함


def test_min_sample_filter(data):
    h, p = data
    assert (sc.filter_pool(h, "타자", "전체", 30)["타수"] >= 30).all()
    assert (sc.filter_pool(p, "투수", "전체", 10)["아웃"] >= 30).all()


def test_pitcher_role_estimate(data):
    _, p = data
    sp = sc.filter_pool(p, "투수", "선발 성향", 1)
    assert (sp["아웃"] >= sp["경기수"] * 9).all()


def test_weights_change_order(data):
    h, _ = data
    pool = sc.filter_pool(h, "타자", "전체", 30)
    only_avg = {k: 0 for k in sc.default_weights("타자", "전체")}
    only_avg["타율"] = 10
    order, _ = sc.ranked(pool, "타자", only_avg)
    assert order.iloc[0]["타율_계산"] == pool["타율_계산"].max()
    only_sb = {k: 0 for k in only_avg}
    only_sb["경기당 도루"] = 10
    order2, _ = sc.ranked(pool, "타자", only_sb)
    assert order2.iloc[0]["경기당_도루"] == pool["경기당_도루"].max()


def test_lower_is_better_direction(data):
    _, p = data
    pool = sc.filter_pool(p, "투수", "전체", 10)
    pct = sc.percentile_table(pool, "투수")
    assert pct.loc[pool["평균자책점"].idxmin(), "평균자책점"] == pct["평균자책점"].max()


def test_zero_weights_gives_nan(data):
    h, _ = data
    pool = sc.filter_pool(h, "타자", "C", 30)
    pct = sc.percentile_table(pool, "타자")
    assert sc.weighted_score(pct, {k: 0 for k in pct.columns}).isna().all()


def test_default_weights_cover_all_metrics():
    for g in sc.HITTER_POSITIONS:
        assert set(sc.default_weights("타자", g)) == {m[0] for m in sc.HITTER_METRICS}
    for g in sc.PITCHER_ROLES:
        assert set(sc.default_weights("투수", g)) == {m[0] for m in sc.PITCHER_METRICS}


def test_auto_summary_no_recommendation(data):
    h, _ = data
    pool = sc.filter_pool(h, "타자", "CF", 30)
    order, pct = sc.ranked(pool, "타자", sc.default_weights("타자", "CF"))
    info = sc.auto_summary(order.iloc[0], pct.iloc[0], "타자", "CF", 1, len(order), 30)
    text = str(info)
    assert "중견수" in info["summary"] and len(info["strengths"]) == 2
    for banned in ("추천", "영입", "보류"):
        assert banned not in text
