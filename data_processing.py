"""데이터 불러오기 및 가공 (인계서 2장).

원칙
- 원본 CSV는 수정하지 않는다. 읽어 온 뒤 '새 열'만 덧붙인 복사본을 쓴다.
- ERA(평균자책점)·WHIP는 KBSA 원본 값을 그대로 쓰고 재계산해 덮어쓰지 않는다.
- 선수 식별은 이름 + 소속 + 연도.
- 투수 이닝 48.1 = 48과 1/3이닝 → 계산은 아웃카운트(145)로 한다.
- 타수 0인 선수의 타율은 '계산 불가'(NaN)로 처리한다.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
HITTERS_PATH = DATA_DIR / "hitters.csv"
PITCHERS_PATH = DATA_DIR / "pitchers.csv"

# KBSA 원본 열 구성 (타자 17열, 투수 20열)
HITTER_COLUMNS = ["이름", "포지션", "연도", "소속", "타율", "경기수", "타석", "타수", "안타",
                  "홈런", "타점", "득점", "도루", "볼넷", "고의4구", "사구", "삼진"]
PITCHER_COLUMNS = ["이름", "포지션", "연도", "소속", "평균자책점", "경기수", "승", "패", "이닝",
                   "피안타", "피홈런", "볼넷", "고의4구", "사구", "삼진", "실점", "자책점",
                   "승부주자", "승률", "WHIP"]
KEY = ["이름", "소속", "연도"]

# 다른 CSV를 끼워 넣을 때 흔히 보이는 다른 열 이름 → 표준 열 이름
COLUMN_ALIASES = {
    "선수명": "이름", "선수": "이름", "팀": "소속", "대학": "소속", "학교": "소속", "시즌": "연도",
    "AVG": "타율", "G": "경기수", "경기": "경기수", "PA": "타석", "AB": "타수", "H": "안타",
    "HR": "홈런", "RBI": "타점", "R": "득점", "SB": "도루", "BB": "볼넷", "SO": "삼진",
    "ERA": "평균자책점", "W": "승", "L": "패", "IP": "이닝", "탈삼진": "삼진",
}


class DataError(Exception):
    """CSV가 없거나 필요한 열이 빠졌을 때."""


def _read(source) -> pd.DataFrame:
    """경로 또는 업로드 파일을 읽는다. UTF-8(BOM 포함) → CP949 순으로 시도."""
    last = None
    for enc in ("utf-8-sig", "cp949"):
        try:
            if hasattr(source, "seek"):
                source.seek(0)
            return pd.read_csv(source, encoding=enc)
        except UnicodeDecodeError as e:
            last = e
        except FileNotFoundError as e:
            raise DataError(f"CSV 파일을 찾을 수 없습니다: {source}") from e
    raise DataError(f"CSV 인코딩을 읽지 못했습니다: {last}")


def _standardize(df: pd.DataFrame, required: list[str], kind: str) -> pd.DataFrame:
    df = df.rename(columns=lambda c: str(c).strip()).rename(columns=COLUMN_ALIASES)
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise DataError(f"{kind} CSV에 필요한 열이 없습니다: {', '.join(missing)}")
    if df.empty:
        raise DataError(f"{kind} CSV에 데이터 행이 없습니다.")
    df = df.copy()
    for c in ("이름", "소속", "포지션"):
        if c in df.columns:
            df[c] = df[c].astype(str).str.strip()   # 원본 파일은 그대로, 복사본에서만 공백 정리
    return df


def innings_to_outs(ip) -> float:
    """야구식 이닝 표기 → 아웃카운트. 48.1 → 145, 48.2 → 146, 0.2 → 2.

    소수 첫째 자리는 '나머지 아웃 수'(0·1·2)이지 10진 소수가 아니다.
    부동소수 오차를 피하려고 문자열로 쪼갠다.
    """
    if ip is None or (isinstance(ip, float) and np.isnan(ip)):
        return np.nan
    s = f"{float(ip):.1f}"
    whole, frac = s.split(".")
    frac = int(frac)
    if frac not in (0, 1, 2):
        raise ValueError(f"이닝 표기가 올바르지 않습니다: {ip} (소수 자리는 0·1·2만 가능)")
    return int(whole) * 3 + frac


def outs_to_innings_text(outs) -> str:
    """145 → '48⅓'."""
    if pd.isna(outs):
        return "-"
    outs = int(outs)
    return f"{outs // 3}" + {0: "", 1: "⅓", 2: "⅔"}[outs % 3]


def _safe_div(a: pd.Series, b: pd.Series) -> pd.Series:
    return np.where(b > 0, a / b.where(b > 0), np.nan)


def load_hitters(source=HITTERS_PATH) -> pd.DataFrame:
    df = _standardize(_read(source), ["이름", "소속", "연도", "경기수", "타수", "안타", "타점", "득점"], "타자")
    for c in [c for c in HITTER_COLUMNS if c not in df.columns]:
        df[c] = np.nan if c != "포지션" else "미지정"

    # 타율: 타수 0이면 계산 불가(NaN). 원본 '타율' 열은 남기고 계산용 열을 따로 둔다.
    df["타율_계산"] = _safe_div(df["안타"], df["타수"])
    df["타율_가능"] = df["타수"] > 0
    df["경기당_타점"] = _safe_div(df["타점"], df["경기수"])
    df["경기당_득점"] = _safe_div(df["득점"], df["경기수"])
    df["경기당_홈런"] = _safe_div(df["홈런"], df["경기수"])
    df["경기당_도루"] = _safe_div(df["도루"], df["경기수"])
    # 약식 출루율: 희생플라이 열이 없어 (안타+볼넷+사구) ÷ 타석으로 계산 (공식 출루율과 조금 다를 수 있음)
    df["약식_출루율"] = _safe_div(df["안타"] + df["볼넷"] + df["사구"], df["타석"])
    df["타수당_홈런"] = _safe_div(df["홈런"], df["타수"])
    df["볼넷률"] = _safe_div(df["볼넷"], df["타석"])
    df["삼진률"] = _safe_div(df["삼진"], df["타석"])
    df["포지션목록"] = df["포지션"].astype(str).str.split(r"\s*,\s*")
    df["선수키"] = df["이름"] + "|" + df["소속"] + "|" + df["연도"].astype(str)
    return df


def load_pitchers(source=PITCHERS_PATH) -> pd.DataFrame:
    df = _standardize(_read(source), ["이름", "소속", "연도", "경기수", "이닝", "평균자책점", "WHIP"], "투수")
    for c in [c for c in PITCHER_COLUMNS if c not in df.columns]:
        df[c] = np.nan

    df["아웃"] = df["이닝"].map(innings_to_outs)
    df["이닝_실수"] = df["아웃"] / 3              # 그래프 X축용 (48⅓ → 48.333)
    df["이닝_표기"] = df["아웃"].map(outs_to_innings_text)
    # 승률: 원본 값은 그대로 두되, 승·패가 모두 0이면 표시용 값은 '계산 불가'
    df["승률_표시"] = np.where((df["승"] + df["패"]) > 0, df["승률"], np.nan)
    df["9이닝당_탈삼진"] = _safe_div(df["삼진"] * 27, df["아웃"])
    df["9이닝당_볼넷"] = _safe_div(df["볼넷"] * 27, df["아웃"])
    df["9이닝당_피안타"] = _safe_div(df["피안타"] * 27, df["아웃"])
    df["9이닝당_피홈런"] = _safe_div(df["피홈런"] * 27, df["아웃"])
    df["경기당_이닝"] = _safe_div(df["아웃"] / 3, df["경기수"])
    # 선발/구원 구분 열이 없어 경기당 3이닝(9아웃) 이상이면 '선발 성향'으로 추정
    df["역할_추정"] = np.where(df["아웃"] >= df["경기수"] * 9, "선발 성향", "구원 성향")
    df["선수키"] = df["이름"] + "|" + df["소속"] + "|" + df["연도"].astype(str)
    return df


def team_summary(hitters: pd.DataFrame, pitchers: pd.DataFrame, top_n: int = 3) -> pd.DataFrame:
    """소속 대학별 집계 (groupby)."""
    def top_sum(s: pd.Series) -> int:
        return int(s.nlargest(top_n).sum())

    h = hitters.groupby("소속").agg(
        타자수=("이름", "size"),
        팀_타점=("타점", "sum"),
        팀_득점=("득점", "sum"),
        상위3_타점=("타점", top_sum),
        상위3_득점=("득점", top_sum),
    )
    p = pitchers.groupby("소속").agg(투수수=("이름", "size"))
    out = h.join(p, how="outer").fillna({"타자수": 0, "투수수": 0, "팀_타점": 0, "팀_득점": 0,
                                         "상위3_타점": 0, "상위3_득점": 0})
    out = out.astype({c: int for c in out.columns})
    # 팀 타점(득점) 합계가 0이면 비율을 계산하지 않는다.
    out["상위3_타점_집중도"] = np.where(out["팀_타점"] > 0, out["상위3_타점"] / out["팀_타점"].where(out["팀_타점"] > 0) * 100, np.nan)
    out["상위3_득점_집중도"] = np.where(out["팀_득점"] > 0, out["상위3_득점"] / out["팀_득점"].where(out["팀_득점"] > 0) * 100, np.nan)
    return out.reset_index()


def data_quality_notes(hitters: pd.DataFrame, pitchers: pd.DataFrame) -> list[str]:
    """원본에서 눈여겨볼 점. 고치지 않고 알리기만 한다."""
    notes = []
    for kind, df in (("타자", hitters), ("투수", pitchers)):
        dup_key = df.duplicated(KEY, keep=False)
        if dup_key.any():
            notes.append(f"{kind}: 이름·소속·연도가 같은 행 {int(dup_key.sum())}개 — 동명이인인지 확인 필요")
        stat_cols = [c for c in df.columns if c in (HITTER_COLUMNS if kind == "타자" else PITCHER_COLUMNS)
                     and c not in ("이름", "포지션")]
        same = df[df.duplicated(stat_cols, keep=False)]
        same = same[same.get("타석", same.get("아웃", 0)) >= 20] if not same.empty else same
        if not same.empty:
            for team, g in same.groupby("소속"):
                notes.append(f"{kind}: {team} 선수 {len(g)}명의 기록이 모든 항목에서 똑같음 — 원본 입력 오류 가능성")
    if (hitters["타수"] == 0).any():
        notes.append(f"타자: 타수 0인 선수 {int((hitters['타수'] == 0).sum())}명 — 타율은 '계산 불가'로 표시")
    no_dec = int(((pitchers["승"] + pitchers["패"]) == 0).sum())
    if no_dec:
        notes.append(f"투수: 승·패가 모두 0인 선수 {no_dec}명 — 원본 승률 0은 '계산 불가'로 표시")
    return notes
