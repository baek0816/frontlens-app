"""Streamlit 화면 테스트 (AppTest).  실행: python -m pytest -q"""
from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "app.py")
H = pd.read_csv(Path(APP).parent / "data" / "hitters.csv")


def run(page):
    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["page"] = page
    at.run()
    assert not at.exception, at.exception
    return at


def test_all_pages_render():
    for page in ["홈", "후보 탐색", "지명 미션", "블라인드 비교", "팀 의존도", "기록 신뢰도"]:
        run(page)


def test_team_select_changes_metric():
    at = run("팀 의존도")
    at.selectbox(key="team_sel").set_value("연세대").run()
    assert not at.exception
    total = H.loc[H["소속"] == "연세대", "타점"].sum()
    assert any(m.value == f"{total}점" for m in at.metric)


def test_pitcher_reliability():
    at = run("기록 신뢰도")
    at.radio(key="rel_kind").set_value("투수").run()
    assert not at.exception


def _visible_text(at):
    parts = [str(e.value) for e in at.markdown] + [str(e.value) for e in at.caption]
    parts += [o for ms in at.multiselect for o in ms.options]
    parts += [df.value.to_string() + " ".join(map(str, df.value.columns)) for df in at.dataframe]
    return " ".join(parts)


def test_blind_hides_then_reveals():
    at = run("블라인드 비교")
    [b for b in at.button if b.label == "무작위 3명"][0].click().run()
    assert not at.exception
    chosen = at.session_state["blind_sel_타자"]
    assert len(chosen) == 3
    df = at.dataframe[0].value
    assert "이름" not in df.index and "소속" not in df.index
    # 공개 전: 선택 메뉴는 익명 번호만, 화면 어디에도 대학 이름이 없어야 함
    assert all(o.startswith("H-") for o in at.multiselect[0].options)
    text = _visible_text(at)
    assert not [t for t in H["소속"].unique() if t in text]
    reveal = [b for b in at.button if b.label == "선수 정보 공개"][0]
    reveal.click().run()
    df2 = at.dataframe[0].value
    assert "이름" in df2.index and "소속" in df2.index


def test_scout_page_hitters_and_pitchers():
    at = run("후보 탐색")
    at.radio(key="sc_group_타자").set_value("SS").run()
    assert not at.exception
    # 기본은 익명: 표에 이름·소속 열이 없어야 함
    lst = [d.value for d in at.dataframe if "익명번호" in d.value.columns][0]
    assert "이름" not in lst.columns and "소속" not in lst.columns
    # 블라인드 모드 끄면 이름·소속 열이 생김
    at.toggle(key="sc_blind").set_value(False).run()
    lst = [d.value for d in at.dataframe if "익명번호" in d.value.columns][0]
    assert "이름" in lst.columns
    at.radio(key="sc_kind").set_value("투수").run()
    assert not at.exception
    at.radio(key="sc_group_투수").set_value("구원 성향").run()
    assert not at.exception


def test_scout_weights_all_zero_warns():
    at = run("후보 탐색")
    for s in at.slider:
        if s.key and s.key.startswith("w|"):
            s.set_value(0)
    at.run()
    assert not at.exception
    assert any("가중치가 모두 0" in w.value for w in at.warning)


def test_mission_pick_and_reveal():
    at = run("지명 미션")
    text = " ".join(m.value for m in at.markdown)
    names = set(H["이름"])
    hidden = [n for n in names if len(n) >= 3 and f"<b>{n}</b>" in text]
    assert not hidden                                  # 지명 전에는 이름 없음
    [b for b in at.button if b.label == "이 선수 지명"][1].click().run()
    assert not at.exception
    assert at.session_state["mission_pick"] == "B"
    assert any("지명 결과" in m.value for m in at.markdown)


def test_mission_join_code_reproducible():
    at = run("지명 미션")
    at.text_input(key="join_code").set_value("3-01234-C")
    [b for b in at.button if b.label == "참가"][0].click().run()
    assert not at.exception
    assert at.session_state["mission_sit"] == 2 and at.session_state["mission_seed"] == 1234
    assert at.session_state["friend_pick"] == "C"
    for sit in range(5):
        at.selectbox(key="mission_sit").set_value(sit).run()
        assert not at.exception
