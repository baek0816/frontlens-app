"""기능 2. 기록 신뢰도 분석 (출전 기회·표본 규모 중심).

CSV는 시즌 합계뿐이라 '경기별 꾸준함'은 검증할 수 없다.
여기서는 같은 기록이라도 몇 타수(몇 이닝)에서 나왔는지를 함께 보여 준다.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

DEFAULT_MIN_AB = 30       # 타자 최소 타수 기본값
DEFAULT_MIN_OUTS = 30     # 투수 최소 아웃 기본값 (= 10이닝)


def league_avg(hitters: pd.DataFrame) -> float:
    """리그 전체 타율 = 전체 안타 ÷ 전체 타수 (선수 타율의 단순 평균이 아님)."""
    ab = hitters["타수"].sum()
    return float(hitters["안타"].sum() / ab) if ab > 0 else np.nan


def flag_hitters(hitters: pd.DataFrame, min_ab: int) -> pd.DataFrame:
    df = hitters.copy()
    df["표본"] = np.where(df["타수"] >= min_ab, "충분", "적음 (해석 주의)")
    df.loc[df["타수"] == 0, "표본"] = "타수 0 (타율 계산 불가)"
    return df


def flag_pitchers(pitchers: pd.DataFrame, min_outs: int) -> pd.DataFrame:
    df = pitchers.copy()
    df["표본"] = np.where(df["아웃"] >= min_outs, "충분", "적음 (해석 주의)")
    return df


def avg_band(p: float, ab_max: int, z: float = 2.0, points: int = 120) -> pd.DataFrame:
    """평균 타자가 n타수를 치면 타율이 어디까지 흔들리는지 (이항분포 근사, ±2 표준오차).

    '운으로도 이 정도는 나온다'는 범위. 이 띠 안의 기록은 평균과 구별하기 어렵다.
    """
    n = np.unique(np.linspace(1, max(ab_max, 2), points).round().astype(int))
    se = np.sqrt(p * (1 - p) / n)
    return pd.DataFrame({"타수": n, "하한": np.clip(p - z * se, 0, 1), "상한": np.clip(p + z * se, 0, 1)})


def sample_counts(df: pd.DataFrame) -> dict:
    return df["표본"].value_counts().to_dict()
