import pandas as pd

from src.comparison_export import comparison_to_csv


def test_blind_export():

    data = pd.DataFrame({
        "선수-A": {
            "이름": "홍길동",
            "소속": "A대학교",
            "타율": "0.320",
            "홈런": "5"
        },

        "선수-B": {
            "이름": "김철수",
            "소속": "B대학교",
            "타율": "0.290",
            "홈런": "8"
        }
    })

    result = comparison_to_csv(data, blind=True)

    text = result.decode("utf-8-sig")

    assert "홍길동" not in text
    assert "김철수" not in text
    assert "선수-A" in text
    assert "0.320" in text


def test_reveal_export():

    data = pd.DataFrame({
        "선수-A": {
            "이름": "홍길동",
            "타율": "0.320"
        }
    })

    result = comparison_to_csv(data, blind=False)

    text = result.decode("utf-8-sig")

    assert "홍길동" in text
