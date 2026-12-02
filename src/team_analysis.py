"""기능 1. 팀 의존도 분석 (팀 공격 기여도 집중도).

상위 3명 타점 집중도(%) = 상위 3명 타점 합계 ÷ 팀 전체 타점 합계 × 100
팀 승패나 전체 전력을 재는 지표가 아니라 '공격 기록이 몇 명에게 몰렸는가'를 나타낸다.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def team_players(hitters: pd.DataFrame, team: str) -> pd.DataFrame:
    """선택한 대학의 타자만, 타점 → 득점 순으로 정렬."""
    df = hitters[hitters["소속"] == team].copy()
    return df.sort_values(["타점", "득점", "타석"], ascending=False).reset_index(drop=True)


def concentration(hitters: pd.DataFrame, team: str, top_n: int = 3) -> dict:
    df = team_players(hitters, team)
    total_rbi = int(df["타점"].sum())
    total_run = int(df["득점"].sum())
    top = df.head(top_n)
    top_rbi = int(top["타점"].sum())
    top_run = int(df["득점"].nlargest(top_n).sum())
    # 상위 3번째와 타점이 같은 선수가 더 있으면 알린다 (누가 들어가도 합계는 같음)
    tie = bool(len(df) > top_n and df["타점"].iloc[top_n] == df["타점"].iloc[top_n - 1])
    return {
        "team": team,
        "players": len(df),
        "total_rbi": total_rbi,
        "total_run": total_run,
        "top_rbi": top_rbi,
        "top_run": top_run,
        "rbi_share": top_rbi / total_rbi * 100 if total_rbi > 0 else np.nan,
        "run_share": top_run / total_run * 100 if total_run > 0 else np.nan,
        "top_keys": top["선수키"].tolist(),
        "tie_at_cutoff": tie,
    }


def league_concentration(team_table: pd.DataFrame) -> pd.DataFrame:
    """50개 대학 집중도 (비교용). team_summary 결과를 받는다."""
    t = team_table[["소속", "타자수", "팀_타점", "상위3_타점", "상위3_타점_집중도"]].copy()
    return t.sort_values("상위3_타점_집중도", ascending=False, na_position="last").reset_index(drop=True)
