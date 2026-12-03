"""지명 미션 로직 테스트."""
import pytest

from src import missions as ms
from src.data_processing import load_hitters, load_pitchers


@pytest.fixture(scope="module")
def data():
    return load_hitters(), load_pitchers()


@pytest.mark.parametrize("i", range(len(ms.SITUATIONS)))
def test_candidates_valid(data, i):
    h, p = data
    sit = ms.SITUATIONS[i]
    pool = ms.pool_for(sit, h, p)
    c1 = ms.draw_candidates(pool, sit, 4821)
    assert len(c1) == 3 and len(set(c1)) == 3
    assert c1 == ms.draw_candidates(pool, sit, 4821)          # 같은 코드 = 같은 후보
    col = "타수" if sit.kind == "타자" else "아웃"
    need = sit.min_sample if sit.kind == "타자" else sit.min_sample * 3
    assert (pool.loc[c1, col] >= need).all()                  # 소표본 후보 없음
    if sit.role:
        assert (pool.loc[c1, "역할_추정"] == sit.role).all()
    for idx in c1:
        for _, col_, _, _ in sit.metrics:
            assert ms.raw_text(pool.loc[idx], col_)


def test_candidates_have_different_strengths(data):
    h, p = data
    sit = ms.SITUATIONS[0]
    pool = ms.pool_for(sit, h, p)
    pct = ms.percentiles(pool, sit)
    tops = {pct.loc[ms.draw_candidates(pool, sit, s)].idxmax().nunique() for s in range(20)}
    assert max(tops) >= 2


def test_codes():
    assert ms.make_code(0, 4821) == "1-04821"
    assert ms.parse_code("1-04821") == (0, 4821, None)
    assert ms.parse_code(" 5-00007-b ") == (4, 7, "B")
    assert ms.parse_code("9-00001") is None and ms.parse_code("abc") is None


def test_raw_text_innings(data):
    _, p = data
    row = p[p["아웃"] == 136].iloc[0]          # 45.1이닝
    assert "45⅓이닝" in ms.raw_text(row, "9이닝당_탈삼진")
