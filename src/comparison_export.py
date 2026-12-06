import pandas as pd

# 선수 신상 정보
IDENTITY_ROWS = {
    "이름",
    "소속",
    "포지션",
    "선수키",
    "연도"
}


def comparison_to_csv(table, blind=True):
    """
    블라인드 선수 비교 결과를 CSV 파일로 변환
    """

    if not isinstance(table, pd.DataFrame):
        raise TypeError("DataFrame 형식이 필요합니다.")

    if table.empty:
        raise ValueError("비교 결과가 없습니다.")

    result = table.copy()

    # 익명 비교 시 신상 정보 제외
    if blind:
        result = result.loc[
            ~result.index.astype(str).isin(IDENTITY_ROWS)
        ]

    if result.empty:
        raise ValueError("내보낼 비교 기록이 없습니다.")

    # 선수별로 행을 정리
    result = result.T

    result.index.name = "선수번호"

    # 한글 엑셀 호환을 위한 UTF-8 BOM
    csv_text = result.to_csv(index=True)

    return ("\ufeff" + csv_text).encode("utf-8")
