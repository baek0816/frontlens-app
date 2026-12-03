"""기능 3. 블라인드 선수 비교.

- 선택 메뉴에는 익명 번호만 나온다 (이름·소속 노출 금지).
- 익명 번호는 세션마다 무작위로 섞어 매기므로 번호 순서로 이름 순서를 짐작할 수 없다.
- 레이더 차트는 '비교 대상 풀(최소 표본 이상) 안에서의 백분위'로 단위를 맞추고,
  원래 기록은 표에 함께 보여 준다.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

# 표에 보여 줄 비교 항목 (인계서 3장 기능 3) : (표시 이름, 데이터 열)
HITTER_ITEMS = [("타율", "타율_계산"), ("경기", "경기수"), ("타수", "타수"), ("안타", "안타"),
                ("홈런", "홈런"), ("타점", "타점"), ("득점", "득점"), ("도루", "도루")]
PITCHER_ITEMS = [("평균자책점", "평균자책점"), ("WHIP", "WHIP"), ("승", "승"), ("패", "패"),
                 ("이닝", "이닝_표기"), ("탈삼진", "삼진"), ("피안타", "피안타"), ("볼넷", "볼넷")]

# 레이더 축 : (표시 이름, 열, 높을수록 좋은가)
# 투수 피안타·볼넷은 누적 개수라 적게 던질수록 '좋아' 보이므로 9이닝당 비율로 바꿔 쓴다.
HITTER_RADAR = [("타율", "타율_계산", True), ("타수(출전)", "타수", True), ("홈런", "홈런", True),
                ("타점", "타점", True), ("득점", "득점", True), ("도루", "도루", True)]
PITCHER_RADAR = [("평균자책점", "평균자책점", False), ("WHIP", "WHIP", False), ("이닝(출전)", "아웃", True),
                 ("9이닝당 탈삼진", "9이닝당_탈삼진", True), ("9이닝당 볼넷", "9이닝당_볼넷", False),
                 ("9이닝당 피안타", "9이닝당_피안타", False)]


def assign_anon_ids(df: pd.DataFrame, prefix: str, seed: int) -> pd.DataFrame:
    """선수키 → 익명 번호. seed가 같으면 같은 번호가 나온다(세션 안에서 고정)."""
    rng = np.random.default_rng(seed)
    order = rng.permutation(len(df))
    width = len(str(len(df)))
    out = df.copy()
    out["익명번호"] = [f"{prefix}-{i + 1:0{width}d}" for i in np.argsort(order)]
    return out


def eligible(df: pd.DataFrame, kind: str, min_sample: int) -> pd.DataFrame:
    col = "타수" if kind == "타자" else "아웃"
    return df[df[col] >= min_sample]


def pick_random(pool: pd.DataFrame, k: int, seed: int) -> list[str]:
    if len(pool) < k:
        return pool["익명번호"].tolist()
    return pool.sample(n=k, random_state=seed)["익명번호"].tolist()


def percentiles(pool: pd.DataFrame, radar: list[tuple]) -> pd.DataFrame:
    """풀 안 백분위(0~100). 낮을수록 좋은 기록은 뒤집어 '높을수록 좋음'으로 맞춘다."""
    out = pd.DataFrame(index=pool.index)
    for label, col, higher in radar:
        out[label] = pool[col].rank(pct=True, method="average", ascending=higher) * 100
    return out


def blind_table(selected: pd.DataFrame, items: list[tuple], reveal: bool) -> pd.DataFrame:
    """비교 표. reveal=False면 이름·소속 열 자체를 만들지 않는다."""
    rows = {}
    for _, r in selected.iterrows():
        col = {}
        if reveal:
            col["이름"] = r["이름"]
            col["소속"] = r["소속"]
        if str(r.get("포지션", "")) not in ("P", "", "nan"):   # 투수는 모두 P라 생략
            col["포지션"] = r.get("포지션", "")
        for label, c in items:
            v = r[c]
            if c in ("타율_계산",):
                v = "계산 불가" if pd.isna(v) else f"{v:.3f}"
            elif c in ("평균자책점", "WHIP"):
                v = f"{v:.2f}"
            elif isinstance(v, (int, np.integer, float, np.floating)) and not pd.isna(v):
                v = f"{int(v)}"
            col[label] = v
        rows[r["익명번호"]] = col
    return pd.DataFrame(rows)
