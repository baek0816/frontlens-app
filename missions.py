"""지명 미션 (블라인드 비교를 '상황 속 선택 게임'으로).

- 경기 상황 하나에 익명 후보 3명. 후보는 각자 다른 강점을 갖도록 뽑아 '정답 없는 고민'이 생기게 한다.
- 지명하면 이름·소속과 전체 기록, 이 상황에서 쓴 기준(가중치)을 공개한다. 정답 판정은 하지 않는다.
- 미션 코드(예: 1-04821)가 같으면 누구나 같은 후보를 받는다 → 친구와 같은 미션을 풀고 선택 비교.
- 최소 표본을 넘은 선수만 후보가 된다 (소표본 선수가 뽑히지 않게).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .data_processing import outs_to_innings_text


@dataclass
class Situation:
    title: str
    desc: str
    kind: str                 # 타자 / 투수
    inning: str
    score: str                # 우리 : 상대
    runners: tuple            # (1루, 2루, 3루)
    min_sample: int           # 타자=타수, 투수=이닝
    role: str | None          # 투수 역할 필터
    metrics: list = field(default_factory=list)   # (표시 이름, 열, 높을수록 좋은가, 가중치)


SITUATIONS = [
    Situation("만루에서 대타 한 명", "두 아웃, 밀어내기 볼넷도 동점이다. 맞히는 능력과 공을 골라내는 능력 중 무엇을 믿을까?",
              "타자", "8회 말 · 2 OUT", "2 : 3", (1, 1, 1), 30, None,
              [("컨택", "타율_계산", True, 40), ("삼진 억제", "삼진률", False, 30), ("선구안", "볼넷률", True, 30)]),
    Situation("공격의 문을 열 1번 타자", "경기 첫 타석. 어떻게든 살아 나가서 뛰어 줄 선수가 필요하다.",
              "타자", "1회 말 · 0 OUT", "0 : 0", (0, 0, 0), 30, None,
              [("출루", "약식_출루율", True, 40), ("선구안", "볼넷률", True, 25), ("주루", "경기당_도루", True, 35)]),
    Situation("한 방이 필요한 마지막 타석", "한 점 차로 지고 있는 9회 말. 2루 주자를 불러들이거나 담장을 넘겨야 한다.",
              "타자", "9회 말 · 1 OUT", "4 : 5", (0, 1, 0), 30, None,
              [("장타력", "타수당_홈런", True, 40), ("타점 생산", "경기당_타점", True, 35), ("컨택", "타율_계산", True, 25)]),
    Situation("리드를 지킬 구원투수", "한 점 앞선 9회 초. 주자를 내보내지 않고 아웃 세 개를 잡아야 한다.",
              "투수", "9회 초 · 0 OUT", "3 : 2", (0, 0, 0), 8, "구원 성향",
              [("탈삼진", "9이닝당_탈삼진", True, 35), ("볼넷 억제", "9이닝당_볼넷", False, 30), ("출루 허용 억제", "WHIP", False, 35)]),
    Situation("연장전을 맡길 투수", "연장 10회, 불펜이 바닥났다. 여러 이닝을 버텨 줄 투수가 필요하다.",
              "투수", "10회 초 · 0 OUT", "6 : 6", (0, 0, 0), 15, None,
              [("이닝 소화", "경기당_이닝", True, 35), ("출루 허용 억제", "WHIP", False, 35), ("실점 억제", "평균자책점", False, 30)]),
]

CODE_RE = re.compile(r"^\s*(\d)-(\d{1,5})(?:-([ABC]))?\s*$", re.I)


def make_code(sit_idx: int, seed: int, pick: str | None = None) -> str:
    return f"{sit_idx + 1}-{seed:05d}" + (f"-{pick}" if pick else "")


def parse_code(code: str):
    """'1-04821' 또는 '1-04821-B' → (sit_idx, seed, pick). 잘못된 코드는 None."""
    m = CODE_RE.match(code or "")
    if not m:
        return None
    idx = int(m.group(1)) - 1
    if not 0 <= idx < len(SITUATIONS):
        return None
    return idx, int(m.group(2)), (m.group(3) or "").upper() or None


def pool_for(sit: Situation, hitters: pd.DataFrame, pitchers: pd.DataFrame) -> pd.DataFrame:
    if sit.kind == "타자":
        pool = hitters[hitters["타수"] >= sit.min_sample]
    else:
        pool = pitchers[pitchers["아웃"] >= sit.min_sample * 3]
        if sit.role:
            pool = pool[pool["역할_추정"] == sit.role]
    return pool.copy()


def percentiles(pool: pd.DataFrame, sit: Situation) -> pd.DataFrame:
    out = pd.DataFrame(index=pool.index)
    for label, col, higher, _ in sit.metrics:
        out[label] = pool[col].rank(pct=True, method="average", ascending=higher) * 100
    return out


def situation_score(pct: pd.DataFrame, sit: Situation) -> pd.Series:
    w = pd.Series({m[0]: m[3] for m in sit.metrics}, dtype=float)
    return (pct[w.index] * w).sum(axis=1) / w.sum()


def draw_candidates(pool: pd.DataFrame, sit: Situation, seed: int) -> list:
    """후보 3명의 인덱스.

    상황 점수 상위 절반에서 12명을 무작위로 뽑은 뒤, 그중 '세 명이 각각 서로 다른 항목에서 1위'인 조합만 고른다.
    그런 조합 가운데 '평균 점수는 높고 세 명의 점수 차이는 작은' 조합을 쓴다 → 모두 괜찮은데 강점이 달라 고민되는 후보.
    """
    from itertools import combinations

    pct = percentiles(pool, sit)
    score = situation_score(pct, sit)
    top = score[score >= score.median()].index
    rng = np.random.default_rng(seed)
    sub = list(rng.choice(top, size=min(12, len(top)), replace=False))
    labels = [m[0] for m in sit.metrics]
    best, best_val = None, -np.inf
    for combo in combinations(sub, 3):
        p = pct.loc[list(combo), labels]
        winners = {p[lb].idxmax() for lb in labels}
        if len(winners) < 3:
            continue
        sc_ = score[list(combo)]
        val = sc_.mean() - 2.5 * (sc_.max() - sc_.min())
        if val > best_val:
            best, best_val = list(combo), val
    if best is None:                        # 드물게 조건을 만족하는 조합이 없으면 항목별 1위로 채운다
        best = []
        for lb in labels:
            for idx in pct.loc[sub, lb].sort_values(ascending=False).index:
                if idx not in best:
                    best.append(idx)
                    break
        best += [i for i in sub if i not in best][: 3 - len(best)]
    order = rng.permutation(len(best))      # A·B·C 순서 섞기
    return [best[i] for i in order][:3]


def raw_text(row: pd.Series, col: str) -> str:
    """백분위 옆에 붙일 원래 기록."""
    ip = outs_to_innings_text(row.get("아웃")) if "아웃" in row else ""
    m = {
        "타율_계산": lambda: f"안타 {int(row['안타'])} / {int(row['타수'])}타수 (타율 {row['타율_계산']:.3f})",
        "삼진률": lambda: f"삼진 {int(row['삼진'])} / {int(row['타석'])}타석",
        "볼넷률": lambda: f"볼넷 {int(row['볼넷'])} / {int(row['타석'])}타석",
        "약식_출루율": lambda: f"출루 {int(row['안타'] + row['볼넷'] + row['사구'])} / {int(row['타석'])}타석",
        "경기당_도루": lambda: f"도루 {int(row['도루'])} / {int(row['경기수'])}경기",
        "타수당_홈런": lambda: f"홈런 {int(row['홈런'])} / {int(row['타수'])}타수",
        "경기당_타점": lambda: f"타점 {int(row['타점'])} / {int(row['경기수'])}경기",
        "경기당_득점": lambda: f"득점 {int(row['득점'])} / {int(row['경기수'])}경기",
        "9이닝당_탈삼진": lambda: f"탈삼진 {int(row['삼진'])} / {ip}이닝",
        "9이닝당_볼넷": lambda: f"볼넷 {int(row['볼넷'])} / {ip}이닝",
        "9이닝당_피홈런": lambda: f"피홈런 {int(row['피홈런'])} / {ip}이닝",
        "WHIP": lambda: f"WHIP {row['WHIP']:.2f} (원본)",
        "평균자책점": lambda: f"평균자책점 {row['평균자책점']:.2f} (원본)",
        "경기당_이닝": lambda: f"{ip}이닝 / {int(row['경기수'])}경기",
        "아웃": lambda: f"{ip}이닝",
    }
    try:
        return m[col]()
    except (KeyError, ValueError, TypeError):
        return ""


def sample_text(row: pd.Series, kind: str) -> str:
    if kind == "타자":
        return f"시즌 {int(row['경기수'])}경기 · {int(row['타석'])}타석"
    return f"시즌 {int(row['경기수'])}경기 · {outs_to_innings_text(row['아웃'])}이닝"
