"""기능 4. 후보 탐색 (시안 A 'Blind Scouter'의 장점을 실제 기록에 맞게 옮김).

A에서 가져온 것
- 포지션별로 보기, 사용자가 조절하는 가중치, 선수별 강점 2·약점 2, 자동 요약 리포트, 익명 번호 기본 표시
B 원칙에 맞게 바꾼 것
- 0~100 '능력치' 대신 실제 기록을 비교 대상 안 백분위로 바꿔 씀 (점수 출처가 분명함)
- S~F 등급·영입 권고 없음. 목록은 '내가 정한 기준으로 정렬한 검토 순서'일 뿐 자동 선발이 아님
- 최소 표본 필터로 소표본 선수가 위로 올라오는 것을 막음
- 수비·주루 세부 기록이 CSV에 없으므로 포지션 가치(수비)는 반영하지 않음
"""
from __future__ import annotations

import numpy as np
import pandas as pd

# (표시 이름, 열, 높을수록 좋은가, 설명)
HITTER_METRICS = [
    ("타율", "타율_계산", True, "안타 ÷ 타수"),
    ("출루율(약식)", "약식_출루율", True, "(안타+볼넷+사구) ÷ 타석"),
    ("장타력", "타수당_홈런", True, "홈런 ÷ 타수"),
    ("볼넷률", "볼넷률", True, "볼넷 ÷ 타석"),
    ("삼진 억제", "삼진률", False, "삼진 ÷ 타석 (낮을수록 좋음)"),
    ("경기당 타점", "경기당_타점", True, "타점 ÷ 경기"),
    ("경기당 득점", "경기당_득점", True, "득점 ÷ 경기"),
    ("경기당 도루", "경기당_도루", True, "도루 ÷ 경기"),
]
PITCHER_METRICS = [
    ("평균자책점", "평균자책점", False, "KBSA 원본 (낮을수록 좋음)"),
    ("WHIP", "WHIP", False, "KBSA 원본 (낮을수록 좋음)"),
    ("탈삼진 능력", "9이닝당_탈삼진", True, "탈삼진 × 27 ÷ 아웃"),
    ("볼넷 억제", "9이닝당_볼넷", False, "볼넷 × 27 ÷ 아웃 (낮을수록 좋음)"),
    ("피홈런 억제", "9이닝당_피홈런", False, "피홈런 × 27 ÷ 아웃 (낮을수록 좋음)"),
    ("이닝 소화", "경기당_이닝", True, "투구 이닝 ÷ 경기"),
    ("총 투구 이닝", "아웃", True, "시즌 전체 아웃 수"),
]

HITTER_POSITIONS = ["전체", "C", "1B", "2B", "3B", "SS", "LF", "CF", "RF", "DH"]
PITCHER_ROLES = ["전체", "선발 성향", "구원 성향"]
POS_KO = {"전체": "전체", "C": "포수", "1B": "1루수", "2B": "2루수", "3B": "3루수", "SS": "유격수",
          "LF": "좌익수", "CF": "중견수", "RF": "우익수", "DH": "지명타자",
          "선발 성향": "선발 성향", "구원 성향": "구원 성향"}

# 기본 가중치(%) — A의 포지션 가중치 생각을 실제 기록 항목에 옮긴 것. 화면에서 바꿀 수 있음.
_H = ["타율", "출루율(약식)", "장타력", "볼넷률", "삼진 억제", "경기당 타점", "경기당 득점", "경기당 도루"]
_P = ["평균자책점", "WHIP", "탈삼진 능력", "볼넷 억제", "피홈런 억제", "이닝 소화", "총 투구 이닝"]
DEFAULT_WEIGHTS = {
    "전체": dict(zip(_H, [20, 20, 10, 5, 5, 15, 15, 10])),
    "C":    dict(zip(_H, [20, 20, 15, 10, 10, 15, 5, 5])),
    "1B":   dict(zip(_H, [15, 20, 25, 5, 5, 20, 5, 5])),
    "2B":   dict(zip(_H, [20, 20, 5, 10, 10, 5, 20, 10])),
    "3B":   dict(zip(_H, [20, 15, 20, 5, 5, 20, 10, 5])),
    "SS":   dict(zip(_H, [20, 20, 5, 10, 10, 5, 15, 15])),
    "LF":   dict(zip(_H, [15, 20, 25, 5, 5, 20, 5, 5])),
    "CF":   dict(zip(_H, [20, 20, 5, 10, 5, 5, 20, 15])),
    "RF":   dict(zip(_H, [15, 20, 25, 5, 5, 20, 5, 5])),
    "DH":   dict(zip(_H, [15, 20, 30, 5, 5, 25, 0, 0])),
    "P전체":     dict(zip(_P, [20, 20, 15, 15, 5, 10, 15])),
    "선발 성향": dict(zip(_P, [20, 20, 15, 15, 5, 10, 15])),
    "구원 성향": dict(zip(_P, [15, 20, 25, 15, 10, 0, 15])),
}


def metrics_for(kind: str) -> list[tuple]:
    return HITTER_METRICS if kind == "타자" else PITCHER_METRICS


def default_weights(kind: str, group: str) -> dict:
    key = ("P전체" if group == "전체" else group) if kind == "투수" else group
    return dict(DEFAULT_WEIGHTS[key])


def filter_pool(df: pd.DataFrame, kind: str, group: str, min_sample: int) -> pd.DataFrame:
    """포지션(역할) + 최소 표본으로 비교 대상 풀을 만든다. min_sample: 타자=타수, 투수=이닝."""
    if kind == "타자":
        pool = df[df["타수"] >= max(1, min_sample)]
        if group != "전체":
            pool = pool[pool["포지션목록"].map(lambda ps: group in ps)]
    else:
        pool = df[df["아웃"] >= max(1, min_sample) * 3]
        if group != "전체":
            pool = pool[pool["역할_추정"] == group]
    return pool.copy()


def percentile_table(pool: pd.DataFrame, kind: str) -> pd.DataFrame:
    """각 항목을 풀 안 백분위(0~100, 높을수록 좋음)로."""
    out = pd.DataFrame(index=pool.index)
    for label, col, higher, _ in metrics_for(kind):
        out[label] = pool[col].rank(pct=True, method="average", ascending=higher) * 100
    return out


def weighted_score(pct: pd.DataFrame, weights: dict) -> pd.Series:
    """가중 평균 백분위. 가중치 합이 0이면 NaN."""
    w = pd.Series({k: v for k, v in weights.items() if k in pct.columns and v > 0}, dtype=float)
    if w.sum() == 0:
        return pd.Series(np.nan, index=pct.index)
    return (pct[w.index] * w).sum(axis=1) / w.sum()


def ranked(pool: pd.DataFrame, kind: str, weights: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    pct = percentile_table(pool, kind)
    out = pool.copy()
    out["기준점수"] = weighted_score(pct, weights)
    out = out.sort_values(["기준점수", "타수" if kind == "타자" else "아웃"], ascending=False)
    return out, pct.loc[out.index]


def strengths_weaknesses(pct_row: pd.Series, n: int = 2) -> tuple[list, list]:
    """강점 = 백분위 상위 2개. 약점 = 하위 2개 중 백분위 50 미만인 것만 (없으면 '뚜렷한 약점 없음')."""
    s = pct_row.dropna().sort_values(ascending=False)
    weak = [m for m in s.index[::-1][:n] if s[m] < 50 and m not in s.index[:n]]
    return list(s.index[:n]), weak


def _top(p: float) -> str:
    """백분위 → '상위 12%' / '하위 20%'."""
    return f"상위 {max(1, round(100 - p))}%" if p >= 50 else f"하위 {max(1, round(p))}%"


def auto_summary(row: pd.Series, pct_row: pd.Series, kind: str, group: str, rank: int, n: int,
                 min_sample: int) -> dict:
    """규칙 기반 자동 요약 (AI 없음). 기록을 말로 풀어 줄 뿐, 영입 권고는 하지 않는다."""
    strong, weak = strengths_weaknesses(pct_row)
    if kind == "타자":
        sample, unit, base = int(row["타수"]), "타수", min_sample
    else:
        sample, unit, base = int(row["아웃"] // 3), "이닝", min_sample
    ratio = sample / base if base else np.inf
    cautions = []
    if ratio < 2:
        cautions.append(f"표본이 기준({base}{unit})의 2배가 안 됩니다 — 몇 경기 결과로 순위가 크게 바뀔 수 있습니다.")
    if kind == "타자" and row["타수"] > 0 and row["타율_계산"] >= 0.4:
        cautions.append("타율 4할 이상은 대학야구에서도 드문 기록입니다 — 기록 신뢰도 화면에서 '운의 범위' 띠와 함께 확인해 보세요.")
    if kind == "투수" and row["역할_추정"] == "구원 성향" and "총 투구 이닝" in strong:
        cautions.append("구원 성향인데 총 이닝이 많습니다 — 선발과 불펜을 오간 투수일 수 있습니다.")
    group_ko = POS_KO.get(group, group)
    line = (f"{group_ko} 비교 대상 {n}명 중 내 기준으로 {rank}번째 · 두드러진 기록: "
            + ", ".join(f"{m}({_top(pct_row[m])})" for m in strong))
    return {
        "summary": line,
        "strengths": [(m, _top(pct_row[m])) for m in strong],
        "weaknesses": [(m, _top(pct_row[m])) for m in weak],
        "sample": f"{sample}{unit} (기준 {base}{unit}의 {ratio:.1f}배)" if np.isfinite(ratio) else f"{sample}{unit}",
        "cautions": cautions,
    }


# 같은 포지션(역할) 중앙값과 나란히 보는 표 — (표시 이름, 열, 표시 형식)
BENCH_HITTER = [("타율", "타율_계산", "avg"), ("출루율(약식)", "약식_출루율", "avg"), ("볼넷률", "볼넷률", "pct"),
                ("삼진률", "삼진률", "pct"), ("홈런 / 타수", "타수당_홈런", "pct"),
                ("경기당 타점", "경기당_타점", "f2"), ("경기당 도루", "경기당_도루", "f2")]
BENCH_PITCHER = [("평균자책점", "평균자책점", "f2"), ("WHIP", "WHIP", "f2"), ("9이닝당 탈삼진", "9이닝당_탈삼진", "f1"),
                 ("9이닝당 볼넷", "9이닝당_볼넷", "f1"), ("9이닝당 피홈런", "9이닝당_피홈런", "f1"),
                 ("경기당 이닝", "경기당_이닝", "f1")]


def _fmt(v, how):
    if pd.isna(v):
        return "-"
    return {"avg": f"{v:.3f}", "pct": f"{v * 100:.1f}%", "f2": f"{v:.2f}", "f1": f"{v:.1f}"}[how]


def position_benchmark(row: pd.Series, pool: pd.DataFrame, kind: str) -> pd.DataFrame:
    """선택 선수 vs 같은 포지션(역할)·최소 표본 이상 선수들의 중앙값. 분모 0인 기록은 제외(NaN)."""
    items = BENCH_HITTER if kind == "타자" else BENCH_PITCHER
    rows = []
    for label, col, how in items:
        vals = pool[col].replace([np.inf, -np.inf], np.nan).dropna()
        rows.append({"기록": label, "이 선수": _fmt(row[col], how),
                     "포지션 중앙값": _fmt(vals.median(), how) if len(vals) else "-", "표본": f"{len(vals)}명"})
    return pd.DataFrame(rows)
