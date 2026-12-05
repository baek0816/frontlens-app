"""FrontLens · 이름보다 데이터로 선수를 비교하는 프로그램 (Streamlit 메인).

실행:  streamlit run app.py
"""
from __future__ import annotations

import secrets

import numpy as np
import pandas as pd
try:
    import plotly.graph_objects as go
    HAS_PLOTLY = True
except ImportError:                 # 브라우저 안 버전(Claude 페이지): plotly.js로 직접 그림
    from src import minifig as go
    HAS_PLOTLY = False
import streamlit as st

from src import blind_comparison as bc
from src import player_analysis as pa
from src import scouting as sc
from src import team_analysis as ta
from src import ui
from src import missions as ms
from src.data_processing import (DataError, data_quality_notes, load_hitters, load_pitchers,
                                 team_summary)

st.set_page_config(page_title="FrontLens · 대학야구 블라인드 스카우팅", page_icon="⚾", layout="wide",
                   initial_sidebar_state="collapsed")
ui.inject_css()

C1, C2, C3, MUTED, INK, INK2 = ui.C1, ui.C2, ui.C3, ui.MUTED, ui.INK, ui.INK2
GOOD, BAD = ui.GOOD, ui.BAD
PLAYER_COLORS = [C1, C2, C3]

PAGES = ["홈", "후보 탐색", "지명 미션", "블라인드 비교", "팀 의존도", "기록 신뢰도"]
P_HOME, P_SCOUT, P_MISSION, P_BLIND, P_TEAM, P_REL = PAGES


def show(fig) -> None:
    fig.update_layout(template="plotly_white", font=dict(family="Noto Sans KR, sans-serif", color=INK),
                      hoverlabel=dict(bgcolor="white"), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#ffffff",
                      title_font=dict(size=16, color=ui.G900))
    m = fig.layout.margin
    if m is None or not m.l:
        fig.update_layout(margin=dict(l=10, r=10, t=44, b=10))
    if not HAS_PLOTLY:
        go.render(fig)
        return
    try:
        st.plotly_chart(fig, width="stretch", theme=None)    # 앱 테마와 상관없이 같은 색
    except TypeError:  # 예전 Streamlit
        st.plotly_chart(fig, use_container_width=True, theme=None)


def table(df: pd.DataFrame, **kw) -> None:
    try:
        st.dataframe(df, width="stretch", hide_index=True, **kw)
    except TypeError:
        st.dataframe(df, use_container_width=True, hide_index=True, **kw)


# ---------------------------------------------------------------- 데이터
@st.cache_data(show_spinner=False)
def _load_default():
    return load_hitters(), load_pitchers()


def get_data():
    up_h = st.session_state.get("up_hitters")
    up_p = st.session_state.get("up_pitchers")
    try:
        if up_h or up_p:
            h = load_hitters(up_h) if up_h else _load_default()[0]
            p = load_pitchers(up_p) if up_p else _load_default()[1]
            return h, p, None
        h, p = _load_default()
        return h, p, None
    except (DataError, ValueError) as e:
        return None, None, str(e)


# ---------------------------------------------------------------- 상단 띠 + 내비
QUERY_PAGES = {"scout": P_SCOUT, "mission": P_MISSION, "blind": P_BLIND, "team": P_TEAM, "rel": P_REL, "home": P_HOME}
qp = st.query_params.get("p")                      # 맨 위 띠의 바로가기 링크(?p=mission 등)
if qp in QUERY_PAGES:
    st.session_state["page"] = QUERY_PAGES[qp]
    del st.query_params["p"]
if st.session_state.get("page") not in PAGES:
    st.session_state["page"] = P_HOME

st.markdown(
    '<div class="fl-util"><div class="in">'
    '<span class="l">KBSA 2026 대학야구 · 시즌 합계 기록으로 보는 블라인드 스카우팅</span>'
    '<span class="r"><a href="?p=mission" target="_self">지명 미션 ›</a>'
    '<a href="?p=blind" target="_self">블라인드 비교 ›</a>'
    '<a href="?p=rel" target="_self">기록 신뢰도 ›</a></span></div></div>', unsafe_allow_html=True)
with st.container(key="bleed-nav"):
    n1, n2, n3 = st.columns([1.15, 5.2, 0.9], vertical_alignment="center")
    n1.markdown(f'<div class="fl-logo">{ui.LOGO_SVG}FrontLens</div>', unsafe_allow_html=True)
    with n2.container(key="fl-nav"):
        st.radio("메뉴", PAGES, key="page", horizontal=True, label_visibility="collapsed")
    with n3.popover("데이터", width="stretch"):
        st.markdown("**KBSA 2026 대학야구** · 시즌 합계 기록")
        st.caption("같은 열 구성의 CSV를 올리면 이 세션에서만 바뀝니다. 원본 파일은 그대로입니다.")
        st.file_uploader("타자 CSV", type="csv", key="up_hitters")
        st.file_uploader("투수 CSV", type="csv", key="up_pitchers")

hitters, pitchers, err = get_data()
if err:
    st.error(f"데이터를 불러오지 못했습니다. {err}")
    st.info("data/hitters.csv, data/pitchers.csv 파일이 있는지, 열 이름이 KBSA 형식과 같은지 확인해 주세요.")
    st.stop()

teams = team_summary(hitters, pitchers)
if "anon_seed" not in st.session_state:          # 익명 번호는 세션 동안 고정 (모든 화면 공통)
    st.session_state["anon_seed"] = secrets.randbelow(2**31)
page = st.session_state["page"]


def go_to(p: str) -> None:
    st.session_state["page"] = p


def anon(kind: str) -> pd.DataFrame:
    base = hitters if kind == "타자" else pitchers
    return bc.assign_anon_ids(base, "H" if kind == "타자" else "P",
                              st.session_state["anon_seed"] + (0 if kind == "타자" else 1))


# ---------------------------------------------------------------- 홈
HERO_ART = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 560" preserveAspectRatio="xMidYMid slice">
<defs><radialGradient id="glow" cx="72%" cy="38%" r="60%"><stop offset="0" stop-color="#3f7a5c" stop-opacity=".9"/>
<stop offset="1" stop-color="{ui.G900}" stop-opacity="0"/></radialGradient>
<linearGradient id="fade" x1="0" y1="0" x2="0" y2="1"><stop offset=".35" stop-color="#0d231b" stop-opacity="0"/>
<stop offset="1" stop-color="#0d231b" stop-opacity=".85"/></linearGradient></defs>
<rect width="1200" height="560" fill="{ui.G900}"/><rect width="1200" height="560" fill="url(#glow)"/>
<g fill="none" stroke="{ui.LIME}" stroke-width="2.2" stroke-opacity=".55">
<path d="M860 520 L640 300 L860 80 L1080 300 Z"/><path d="M860 520 L470 130 M860 520 L1250 130" stroke-opacity=".25"/>
<path d="M600 120 Q860 -60 1120 120" stroke-opacity=".3"/><circle cx="860" cy="318" r="26" stroke-opacity=".45"/></g>
<g fill="{ui.LIME}"><rect x="846" y="506" width="28" height="28" transform="rotate(45 860 520)"/>
<rect x="1068" y="288" width="24" height="24" transform="rotate(45 1080 300)"/>
<rect x="848" y="68" width="24" height="24" transform="rotate(45 860 80)"/>
<rect x="628" y="288" width="24" height="24" transform="rotate(45 640 300)"/></g>
<g fill="#ffffff" fill-opacity=".8"><circle cx="760" cy="200" r="5"/><circle cx="800" cy="170" r="4"/><circle cx="935" cy="185" r="6"/>
<circle cx="980" cy="225" r="4"/><circle cx="905" cy="140" r="4"/><circle cx="745" cy="330" r="5"/><circle cx="960" cy="360" r="5"/>
<circle cx="830" cy="250" r="3.5"/><circle cx="1010" cy="160" r="3.5"/><circle cx="700" cy="250" r="3.5"/></g>
<circle cx="960" cy="360" r="58" fill="#ffffff" fill-opacity=".06" stroke="#ffffff" stroke-width="7"/>
<line x1="1003" y1="403" x2="1058" y2="458" stroke="#ffffff" stroke-width="13" stroke-linecap="round"/>
<rect width="1200" height="560" fill="url(#fade)"/></svg>"""

TILE_ART = {
    "scout": '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 140"><g fill="#c8e27a" fill-opacity=".85"><rect x="20" y="70" width="22" height="50" rx="4"/><rect x="56" y="40" width="22" height="80" rx="4"/><rect x="92" y="85" width="22" height="35" rx="4"/><rect x="128" y="20" width="22" height="100" rx="4"/><rect x="164" y="55" width="22" height="65" rx="4"/></g></svg>',
    "mission": '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 140"><g fill="none" stroke="#c8e27a" stroke-width="3"><path d="M100 130 L40 70 L100 10 L160 70 Z"/></g><g fill="#c8e27a"><rect x="92" y="122" width="16" height="16" transform="rotate(45 100 130)"/><rect x="153" y="63" width="14" height="14" transform="rotate(45 160 70)"/><rect x="93" y="3" width="14" height="14" transform="rotate(45 100 10)"/><rect x="33" y="63" width="14" height="14" transform="rotate(45 40 70)"/></g></svg>',
    "blind": '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 140"><g fill="none" stroke="#c8e27a" stroke-width="4" stroke-linecap="round"><path d="M30 70 Q100 10 170 70 Q100 130 30 70 Z"/><circle cx="100" cy="70" r="20"/><line x1="40" y1="120" x2="160" y2="20"/></g></svg>',
    "team": '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 140"><g fill="#c8e27a"><rect x="20" y="30" width="16" height="90" rx="3"/><rect x="44" y="55" width="16" height="65" rx="3"/><rect x="68" y="72" width="16" height="48" rx="3"/></g><g fill="#c8e27a" fill-opacity=".35"><rect x="92" y="95" width="16" height="25" rx="3"/><rect x="116" y="100" width="16" height="20" rx="3"/><rect x="140" y="104" width="16" height="16" rx="3"/><rect x="164" y="110" width="16" height="10" rx="3"/></g></svg>',
    "rel": '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 140"><path d="M10 70 Q60 20 190 62 L190 78 Q60 120 10 70 Z" fill="#c8e27a" fill-opacity=".18"/><g fill="#c8e27a"><circle cx="30" cy="30" r="4"/><circle cx="40" cy="115" r="4"/><circle cx="70" cy="50" r="4"/><circle cx="90" cy="95" r="4"/><circle cx="120" cy="64" r="5"/><circle cx="150" cy="74" r="5"/><circle cx="175" cy="68" r="5"/><circle cx="135" cy="80" r="4"/></g></svg>',
}

ICON = {
    "era": '<svg viewBox="0 0 40 40" fill="none" stroke="currentColor" stroke-width="2"><rect x="7" y="5" width="26" height="30" rx="3"/><path d="M13 13h14M13 19h14M13 25h8"/></svg>',
    "ip": '<svg viewBox="0 0 40 40" fill="none" stroke="currentColor" stroke-width="2"><circle cx="20" cy="20" r="14"/><path d="M20 10v10l7 4"/></svg>',
    "ab": '<svg viewBox="0 0 40 40" fill="none" stroke="currentColor" stroke-width="2"><path d="M8 30L30 8"/><circle cx="12" cy="12" r="4"/><circle cx="28" cy="28" r="4"/></svg>',
    "id": '<svg viewBox="0 0 40 40" fill="none" stroke="currentColor" stroke-width="2"><rect x="5" y="9" width="30" height="22" rx="3"/><circle cx="14" cy="19" r="4"/><path d="M9 27c1.5-3 8.5-3 10 0M23 16h8M23 21h8"/></svg>',
}


def section_head(eng: str, title: str, desc: str = "") -> None:
    st.markdown(f'<div class="fl-sec"><div class="eng">{eng}</div><div class="ttl">{title}</div>'
                + (f'<div class="dsc">{desc}</div>' if desc else "") + "</div>", unsafe_allow_html=True)


def page_main():
    n_rec = len(hitters) + len(pitchers)
    tile_bg = {"scout": "#1f4535, #173e32", "mission": "#285a43, #1b4433", "blind": "#173a2e, #0f2a20",
               "team": "#2b5a45, #1f4535", "rel": "#1d4636, #12301f"}
    st.markdown("<style>.st-key-bleed-hero{background-image:" + ui.svg_url(HERO_ART) + "}"
                + "".join(f".st-key-tile-{k}{{background-image:{ui.svg_url(TILE_ART[k])},linear-gradient(150deg,{c})}}"
                          for k, c in tile_bg.items()) + "</style>", unsafe_allow_html=True)
    with st.container(key="bleed-hero"):
        st.markdown('<div class="fl-hero-text"><div class="k">BASEBALL DATA LENS · 2026 SEASON</div>'
                    '<div class="h1">이름을 지우면,<br>기록이 보입니다</div>'
                    '<p>FrontLens는 2026 대학야구 기록으로 선수를 나란히 비교합니다. 자동 선발도, 등급도 없이.</p></div>',
                    unsafe_allow_html=True)
        c1, c2, _ = st.columns([1.05, 0.9, 3])
        c1.button("선수 탐색 시작", key="hero_go1", type="primary", on_click=go_to, args=(P_SCOUT,))
        c2.button("지명 미션", key="hero_go2", on_click=go_to, args=(P_MISSION,))
        st.markdown('<div class="fl-dots"><i class="on"></i><i></i><i></i></div>', unsafe_allow_html=True)

    section_head("Explore", "무엇을 볼 수 있나요", "다섯 가지 화면으로, 이름이 아니라 기록에서 출발합니다.")
    tiles = [
        ("scout", P_SCOUT, "Scouting Board", "후보 탐색", "포지션과 가중치로 검토 순서 정하기"),
        ("mission", P_MISSION, "Draft Room", "지명 미션", "상황 하나, 익명 후보 셋"),
        ("blind", P_BLIND, "Blind Compare", "블라인드 비교", "이름을 가리고 2~3명 비교"),
        ("team", P_TEAM, "Team Context", "팀 의존도", "타점이 몇 명에게 몰려 있나"),
        ("rel", P_REL, "Sample Check", "기록 신뢰도", "충분한 타수·이닝에서 나온 기록인가"),
    ]
    rows = [st.columns(3, gap="medium"), st.columns([2, 1], gap="medium")]
    cols = rows[0] + rows[1]
    for col, (k, target, eng, title, desc) in zip(cols, tiles):
        with col.container(key=f"tile-{k}"):
            st.markdown(f'<div class="fl-tile-text">'
                        f'<div class="eng">{eng}</div><div class="ttl">{title}</div><div class="dsc">{desc}</div></div>',
                        unsafe_allow_html=True)
            st.button("바로가기 ↗", key=f"go_{k}", on_click=go_to, args=(target,))

    section_head("Data", "2026 대학야구 기록", "KBSA(대한야구소프트볼협회) 시즌 합계 기록 · 추가 데이터 수집 없음")
    st.markdown(
        '<div class="fl-numbers">'
        f'<div><span>Hitters</span><b>{len(hitters):,}<small>명</small></b><em>타자 · 17개 기록</em></div>'
        f'<div><span>Pitchers</span><b>{len(pitchers):,}<small>명</small></b><em>투수 · 20개 기록</em></div>'
        f'<div><span>Universities</span><b>{teams["소속"].nunique()}<small>개</small></b><em>대학</em></div>'
        f'<div><span>Records</span><b>{n_rec:,}<small>건</small></b><em>2026 시즌</em></div></div>',
        unsafe_allow_html=True)

    with st.container(key="bleed-band"):
        st.markdown('<div class="fl-band">Blind First<span>.</span></div>', unsafe_allow_html=True)
    with st.container(key="bleed-message"):
        st.markdown('<div class="fl-msg"><div class="h2">기록만 보고 먼저 고르고, 이름은 마지막에</div>'
                    '<p>익명 후보 셋 중 한 명을 지명해 보세요. 정체를 공개했을 때, 내 판단이 무엇에 기댔는지 보입니다.</p></div>',
                    unsafe_allow_html=True)
        st.button("지명 미션 해 보기", key="band_go", on_click=go_to, args=(P_MISSION,))

    section_head("How to read", "기록을 읽는 원칙")
    rules = [("era", "ERA·WHIP", "KBSA 원본 값 사용"), ("ip", "이닝 48.1", "= 48⅓이닝 (아웃 145)"),
             ("ab", "타수 0", "타율은 계산 불가"), ("id", "선수 구분", "이름 + 소속 + 연도")]
    st.markdown('<div class="fl-icons">' + "".join(
        f'<div><i>{ICON[k]}</i><b>{t}</b><span>{d}</span></div>' for k, t, d in rules) + "</div>",
        unsafe_allow_html=True)

    notes = data_quality_notes(hitters, pitchers)
    if notes:
        st.markdown('<div class="fl-list"><div class="hd"><div class="h3">원본 데이터 점검</div><span>고치지 않고 알려 드립니다</span></div>'
                    + "".join(f'<div class="row"><span class="n">{i:02d}</span><p>{ui.esc(n.split(": ", 1)[-1])}</p>'
                              f'<span class="t">{ui.esc(n.split(":", 1)[0])}</span></div>'
                              for i, n in enumerate(notes, 1)) + "</div>", unsafe_allow_html=True)


# ---------------------------------------------------------------- ② 팀 의존도
def page_team():
    ui.page_head("TEAM CONTEXT", "팀 의존도 분석", "팀 공격 기여도 집중도 — 한 대학의 공격 기록이 소수 선수에게 몰려 있는지 확인합니다.")
    team_list = sorted(hitters["소속"].unique())
    team = st.selectbox("분석할 대학", team_list, key="team_sel")
    res = ta.concentration(hitters, team)
    df = ta.team_players(hitters, team)
    if df.empty:
        st.info("이 대학의 타자 기록이 없습니다.")
        return

    league = ta.league_concentration(teams)
    rank = int(league.index[league["소속"] == team][0]) + 1 if team in set(league["소속"]) else None
    med = league["상위3_타점_집중도"].median()

    c = st.columns(4)
    if np.isnan(res["rbi_share"]):
        c[0].metric("상위 3명 타점 집중도", "계산 안 함")
        st.warning("이 대학은 팀 타점 합계가 0이라 비율을 계산하지 않았습니다.")
    else:
        c[0].metric("상위 3명 타점 집중도", f"{res['rbi_share']:.1f}%",
                    delta=f"{res['rbi_share'] - med:+.1f}%p (50개 대학 중앙값 대비)", delta_color="off")
    c[1].metric("팀 전체 타점", f"{res['total_rbi']}점")
    c[2].metric("상위 3명 타점 합계", f"{res['top_rbi']}점")
    c[3].metric("등록 타자 수", f"{res['players']}명")
    if res["tie_at_cutoff"]:
        st.caption("※ 3위와 타점이 같은 선수가 더 있습니다. 누구를 넣어도 상위 3명 합계는 같습니다.")

    # 선수별 타점·득점 막대
    top_set = set(res["top_keys"])
    labels = [f"{'★ ' if k in top_set else ''}{n}" for n, k in zip(df["이름"], df["선수키"])]
    fig = go.Figure()
    fig.add_bar(name="타점", x=labels, y=df["타점"], marker_color=C1,
                hovertemplate="%{x}<br>타점 %{y}<extra></extra>")
    fig.add_bar(name="득점", x=labels, y=df["득점"], marker_color=C2,
                hovertemplate="%{x}<br>득점 %{y}<extra></extra>")
    fig.update_layout(title=f"{team} 선수별 타점·득점 (★ = 타점 상위 3명)", barmode="group", bargap=0.25,
                      bargroupgap=0.08, legend=dict(orientation="h", y=1.08, x=1, xanchor="right"),
                      yaxis_title="개수", xaxis_tickangle=-45, height=430)
    fig.update_traces(marker_line_width=0)
    show(fig)

    st.markdown('<div class="fl-warn"><b>해석 주의</b> · 이 지표는 팀의 승패나 전체 전력을 재지 않습니다. '
                '집중도가 높다는 것은 "타점이 소수에게 몰렸다"는 뜻일 뿐, 그 팀이 강하거나 약하다는 뜻이 아닙니다. '
                '출전이 적은 선수가 많은 팀일수록 집중도가 높게 나오기 쉽습니다.</div>', unsafe_allow_html=True)
    st.write("")

    # 50개 대학 속 위치
    with st.expander(f"50개 대학 중 위치 보기 (집중도 높은 순 {rank}위)" if rank else "50개 대학 비교"):
        lg = league.dropna(subset=["상위3_타점_집중도"]).sort_values("상위3_타점_집중도")
        colors = [C1 if t == team else MUTED for t in lg["소속"]]
        fig2 = go.Figure(go.Bar(x=lg["상위3_타점_집중도"], y=lg["소속"], orientation="h", marker_color=colors,
                                customdata=np.stack([lg["팀_타점"], lg["상위3_타점"]], axis=1),
                                hovertemplate="%{y}<br>집중도 %{x:.1f}%<br>상위3 %{customdata[1]} / 팀 %{customdata[0]}타점<extra></extra>"))
        fig2.add_vline(x=med, line_dash="dot", line_color=INK2,
                       annotation_text=f"중앙값 {med:.1f}%", annotation_position="top")
        fig2.update_layout(title="대학별 상위 3명 타점 집중도", xaxis_title="%", height=max(500, 17 * len(lg)),
                           showlegend=False)
        show(fig2)

    with st.expander("선수별 기록 표"):
        t = df[["이름", "포지션", "경기수", "타석", "타수", "타점", "득점", "홈런", "경기당_타점", "경기당_득점"]].copy()
        t["팀 타점 중 비중(%)"] = (t["타점"] / res["total_rbi"] * 100).round(1) if res["total_rbi"] > 0 else np.nan
        table(t.round({"경기당_타점": 2, "경기당_득점": 2}))


# ---------------------------------------------------------------- ③ 기록 신뢰도
def page_reliability():
    ui.page_head("SAMPLE CHECK", "기록 신뢰도 분석", "높은 성적이 충분한 출전 기회에서 나왔는지 함께 봅니다. "
                 "시즌 합계 기록이라 '경기별 꾸준함'은 측정할 수 없고, 표본 규모를 기준으로 판단합니다.")
    kind = st.radio("대상", ["타자", "투수"], horizontal=True, key="rel_kind")
    team_opt = ["전체 대학"] + sorted(hitters["소속"].unique())
    team = st.selectbox("대학 필터", team_opt, key="rel_team")
    if kind == "타자":
        _rel_hitters(team)
    else:
        _rel_pitchers(team)


def _rel_hitters(team):
    max_ab = int(hitters["타수"].max())
    min_ab = st.slider("최소 타수 기준 (이보다 적으면 '표본 적음')", 1, max_ab, pa.DEFAULT_MIN_AB, key="min_ab")
    df = pa.flag_hitters(hitters, min_ab)
    if team != "전체 대학":
        df = df[df["소속"] == team]
    if df.empty:
        st.info("조건에 맞는 타자가 없습니다.")
        return
    lg = pa.league_avg(hitters)
    cnt = pa.sample_counts(df)
    c = st.columns(4)
    c[0].metric("표본 충분", f"{cnt.get('충분', 0)}명")
    c[1].metric("표본 적음", f"{cnt.get('적음 (해석 주의)', 0)}명")
    c[2].metric("타수 0 (타율 계산 불가)", f"{cnt.get('타수 0 (타율 계산 불가)', 0)}명")
    c[3].metric("리그 타율", f"{lg:.3f}", help="전체 안타 ÷ 전체 타수")

    plot = df[df["타수"] > 0]
    band_on = st.checkbox("평균 타자의 '운의 범위' 띠 보기 (±2 표준오차)", value=True)
    fig = go.Figure()
    if band_on:
        b = pa.avg_band(lg, int(plot["타수"].max()))
        fig.add_scatter(x=b["타수"], y=b["상한"], mode="lines", line=dict(width=0), hoverinfo="skip", showlegend=False)
        fig.add_scatter(x=b["타수"], y=b["하한"], mode="lines", line=dict(width=0), fill="tonexty",
                        fillcolor="rgba(37,125,224,0.10)", name="평균 타자의 ±2SE 범위", hoverinfo="skip")
    fig.add_hline(y=lg, line_dash="dot", line_color=INK2, annotation_text=f"리그 타율 {lg:.3f}",
                  annotation_position="bottom right")
    for label, color, size, op in [("적음 (해석 주의)", MUTED, 8, 0.75), ("충분", C1, 9, 0.9)]:
        s = plot[plot["표본"] == label]
        fig.add_scatter(x=s["타수"], y=s["타율_계산"], mode="markers", name=f"표본 {label}",
                        marker=dict(color=color, size=size, opacity=op, line=dict(color="white", width=1.5)),
                        customdata=np.stack([s["이름"], s["소속"], s["안타"], s["경기수"], s["타석"]], axis=1),
                        hovertemplate="<b>%{customdata[0]}</b> (%{customdata[1]})<br>타율 %{y:.3f}<br>"
                                      "%{x}타수 %{customdata[2]}안타 · %{customdata[3]}경기 · %{customdata[4]}타석<extra></extra>")
    fig.add_vline(x=min_ab, line_dash="dash", line_color=C2, annotation_text=f"기준 {min_ab}타수",
                  annotation_position="top")
    fig.update_layout(title="타수와 타율 — 점 하나가 선수 한 명", xaxis_title="타수", yaxis_title="타율",
                      yaxis_tickformat=".3f", height=520, legend=dict(orientation="h", y=-0.15))
    show(fig)
    st.markdown('<div class="fl-note">타수가 적을수록 타율은 0이나 0.500 이상처럼 극단으로 흩어집니다. '
                '파란 띠는 "리그 평균 타자도 이 타수에서는 운으로 이 정도까지 오르내린다"는 범위입니다. '
                '띠 안에 있는 기록은 평균과 구별하기 어렵고, 많은 타수에서 띠 위에 있는 기록일수록 믿을 만합니다.</div>',
                unsafe_allow_html=True)
    st.write("")

    st.subheader("선수 기록 표")
    only = st.checkbox("표본 충분한 선수만", value=False, key="only_h")
    t = df[df["표본"] == "충분"] if only else df
    t = t[["이름", "소속", "포지션", "경기수", "타석", "타수", "안타", "타율_계산", "홈런", "타점", "득점", "도루", "표본"]]
    t = t.sort_values(["타율_계산", "타수"], ascending=False).rename(columns={"타율_계산": "타율"})
    table(t, column_config={"타율": st.column_config.NumberColumn(format="%.3f")})
    st.caption("타율이 비어 있는 행 = 타수 0, 계산 불가")


def _rel_pitchers(team):
    min_ip = st.slider("최소 투구 이닝 기준 (이보다 적으면 '표본 적음')", 1, int(pitchers["아웃"].max() // 3),
                       pa.DEFAULT_MIN_OUTS // 3, key="min_ip")
    metric = st.radio("Y축 기록", ["평균자책점", "WHIP"], horizontal=True, key="pit_metric")
    df = pa.flag_pitchers(pitchers, min_ip * 3)
    if team != "전체 대학":
        df = df[df["소속"] == team]
    if df.empty:
        st.info("조건에 맞는 투수가 없습니다.")
        return
    outs = pitchers["아웃"].sum()
    lg_era = pitchers["자책점"].sum() * 27 / outs
    lg_whip = (pitchers["피안타"].sum() + pitchers["볼넷"].sum()) * 3 / outs
    ref = lg_era if metric == "평균자책점" else lg_whip
    cnt = pa.sample_counts(df)
    c = st.columns(4)
    c[0].metric("표본 충분", f"{cnt.get('충분', 0)}명")
    c[1].metric("표본 적음", f"{cnt.get('적음 (해석 주의)', 0)}명")
    c[2].metric("리그 평균자책점(참고)", f"{lg_era:.2f}", help="전체 자책점 × 27 ÷ 전체 아웃. 선수 개인 ERA는 원본 값 사용")
    c[3].metric("리그 WHIP(참고)", f"{lg_whip:.2f}", help="(전체 피안타 + 볼넷) × 3 ÷ 전체 아웃")

    cap_default = float(np.ceil(df[metric].quantile(0.95))) if len(df) > 5 else float(df[metric].max())
    cap = st.checkbox(f"극단값 잘라 보기 (Y축 0~{cap_default:g}까지만)", value=True, key="pit_cap")
    fig = go.Figure()
    fig.add_hline(y=ref, line_dash="dot", line_color=INK2, annotation_text=f"리그 {metric} {ref:.2f}",
                  annotation_position="top right")
    for label, color, size, op in [("적음 (해석 주의)", MUTED, 8, 0.75), ("충분", C1, 9, 0.9)]:
        s = df[df["표본"] == label]
        fig.add_scatter(x=s["이닝_실수"], y=s[metric], mode="markers", name=f"표본 {label}",
                        marker=dict(color=color, size=size, opacity=op, line=dict(color="white", width=1.5)),
                        customdata=np.stack([s["이름"], s["소속"], s["이닝_표기"], s["경기수"], s["삼진"],
                                             s["평균자책점"], s["WHIP"]], axis=1),
                        hovertemplate="<b>%{customdata[0]}</b> (%{customdata[1]})<br>%{customdata[2]}이닝 · "
                                      "%{customdata[3]}경기 · 탈삼진 %{customdata[4]}<br>"
                                      "ERA %{customdata[5]:.2f} · WHIP %{customdata[6]:.2f}<extra></extra>")
    fig.add_vline(x=min_ip, line_dash="dash", line_color=C2, annotation_text=f"기준 {min_ip}이닝",
                  annotation_position="top")
    fig.update_layout(title=f"투구 이닝과 {metric} — 낮을수록 좋은 기록", xaxis_title="투구 이닝",
                      yaxis_title=metric, height=520, legend=dict(orientation="h", y=-0.15))
    if cap:
        fig.update_yaxes(range=[0, cap_default])
        hidden = int((df[metric] > cap_default).sum())
        if hidden:
            st.caption(f"※ {metric} {cap_default:g} 초과 {hidden}명은 그래프 밖에 있습니다 (표에는 모두 있음). 대부분 이닝이 매우 적은 투수입니다.")
    show(fig)
    st.markdown('<div class="fl-warn"><b>해석 주의</b> · 투구 이닝이 적은 투수의 평균자책점·WHIP는 한두 경기 결과로 크게 바뀝니다. '
                '1이닝 무실점이면 ERA 0.00, 1이닝 4실점이면 36.00이 됩니다. 기준 이닝 미만 투수는 회색으로 표시했습니다.</div>',
                unsafe_allow_html=True)
    st.write("")

    st.subheader("선수 기록 표")
    only = st.checkbox("표본 충분한 선수만", value=False, key="only_p")
    t = df[df["표본"] == "충분"] if only else df
    t = t.sort_values(["아웃"], ascending=False)[
        ["이름", "소속", "경기수", "이닝", "이닝_표기", "아웃", "평균자책점", "WHIP", "승", "패", "삼진", "피안타", "볼넷", "표본"]]
    table(t.rename(columns={"이닝": "이닝(원본)", "이닝_표기": "이닝", "삼진": "탈삼진"}),
          column_config={"평균자책점": st.column_config.NumberColumn(format="%.2f"),
                         "WHIP": st.column_config.NumberColumn(format="%.2f")})
    st.caption("이닝(원본) 48.1 = 48⅓이닝 = 145아웃 · ERA·WHIP는 KBSA 원본 값")


# ---------------------------------------------------------------- ④ 블라인드 비교
def page_blind():
    ui.page_head("BLIND COMPARE", "블라인드 선수 비교", "이름·소속을 가린 채 기록만 먼저 비교합니다. 비교를 마친 뒤 '선수 정보 공개'를 누르세요.")

    seed = st.session_state["anon_seed"]

    kind = st.radio("비교 유형", ["타자", "투수"], horizontal=True, key="blind_kind",
                    help="타자는 타자끼리, 투수는 투수끼리만 비교합니다.")
    if kind == "타자":
        base, items, radar, unit = bc.assign_anon_ids(hitters, "H", seed), bc.HITTER_ITEMS, bc.HITTER_RADAR, "타수"
        min_s = st.slider("비교 대상 최소 타수", 1, 80, pa.DEFAULT_MIN_AB, key="blind_min_ab",
                          help="출전이 너무 적은 선수끼리 비교하지 않도록 거릅니다.")
        pool = bc.eligible(base, kind, min_s)
    else:
        base, items, radar, unit = bc.assign_anon_ids(pitchers, "P", seed + 1), bc.PITCHER_ITEMS, bc.PITCHER_RADAR, "이닝"
        min_s = st.slider("비교 대상 최소 투구 이닝", 1, 40, pa.DEFAULT_MIN_OUTS // 3, key="blind_min_ip")
        pool = bc.eligible(base, kind, min_s * 3)

    if len(pool) < 2:
        st.info(f"조건에 맞는 {kind}가 2명 미만입니다. 최소 {unit} 기준을 낮춰 주세요.")
        return

    sel_key = f"blind_sel_{kind}"
    options = sorted(pool["익명번호"])
    cur = [x for x in st.session_state.get(sel_key, []) if x in set(options)]
    st.session_state[sel_key] = cur

    def _reset_reveal():
        st.session_state["revealed"] = False

    def _random(k: int):
        st.session_state[sel_key] = bc.pick_random(pool, k, secrets.randbelow(2**31))
        _reset_reveal()

    c1, c2, c3 = st.columns([1, 1, 3])
    c1.button("무작위 2명", on_click=_random, args=(2,), width="stretch")
    c2.button("무작위 3명", on_click=_random, args=(3,), width="stretch")
    with c3:
        st.multiselect("또는 익명 번호로 직접 고르기 (2~3명)", options, max_selections=3, key=sel_key,
                       on_change=_reset_reveal, help=f"번호는 세션마다 무작위로 매겨집니다. 대상 {len(pool)}명.")

    chosen = st.session_state.get(sel_key, [])
    if len(chosen) < 2:
        st.info("비교할 선수를 2~3명 고르세요. '무작위' 버튼을 누르면 바로 시작합니다.")
        return

    sel = pool.set_index("익명번호").loc[chosen].reset_index()
    revealed = st.session_state.get("revealed", False)

    # 레이더 (풀 안 백분위)
    pct = bc.percentiles(pool, radar)
    pct.index = pool["익명번호"].values
    axes = [r[0] for r in radar]
    fig = go.Figure()
    for i, aid in enumerate(chosen):
        r = sel[sel["익명번호"] == aid].iloc[0]
        name = f"{aid} · {r['이름']} ({r['소속']})" if revealed else aid
        vals = pct.loc[aid, axes].tolist()
        fig.add_scatterpolar(r=vals + vals[:1], theta=axes + axes[:1], name=name, fill="toself",
                             line=dict(color=PLAYER_COLORS[i], width=2), opacity=0.85,
                             marker=dict(size=8, color=PLAYER_COLORS[i], line=dict(color="white", width=1.5)),
                             fillcolor=_rgba(PLAYER_COLORS[i], 0.12),
                             hovertemplate="%{theta}: 백분위 %{r:.0f}<extra>" + aid + "</extra>")
    fig.update_layout(polar=dict(radialaxis=dict(range=[0, 100], tickvals=[25, 50, 75, 100], ticksuffix="",
                                                 gridcolor="#e6e6e6"),
                                 angularaxis=dict(gridcolor="#e6e6e6")),
                      title=f"비교 대상 {kind} {len(pool)}명 안에서의 백분위 (바깥일수록 좋음)",
                      legend=dict(orientation="h", y=-0.12), height=480)
    fig.update_layout(margin=dict(l=80, r=80, t=50, b=10))

    left, right = st.columns([1.1, 1])
    with left:
        show(fig)
        st.caption("단위가 다른 기록을 한 그림에 놓기 위해 백분위로 맞췄습니다. 50 = 비교 대상의 가운데. "
                   + ("평균자책점·WHIP·9이닝당 볼넷·피안타는 낮을수록 바깥에 그렸습니다." if kind == "투수"
                      else "누적 기록(홈런·타점 등)은 출전이 많을수록 커집니다 — '타수(출전)' 축과 함께 보세요."))
    with right:
        st.markdown("**원래 기록**")
        bt = bc.blind_table(sel, items, revealed)
        h_px = 35 * (len(bt) + 1) + 3
        try:
            st.dataframe(bt, width="stretch", height=h_px)
        except TypeError:
            st.dataframe(bt, use_container_width=True, height=h_px)
        if bt.drop(index=["이름", "소속", "포지션"], errors="ignore").T.duplicated().any():
            st.warning("기록이 모든 항목에서 똑같은 선수가 있습니다. 레이더 차트에서 선이 겹쳐 보이며, "
                       "원본 입력 오류일 수 있습니다.")
        if not revealed:
            st.markdown('<div class="fl-note">🔒 이름과 소속은 가려져 있습니다. 기록만 보고 먼저 판단해 보세요.</div>',
                        unsafe_allow_html=True)
            st.write("")
            st.button("선수 정보 공개", type="primary", on_click=lambda: st.session_state.update(revealed=True),
                      width="stretch")
        else:
            st.success("공개됨 — 기록만 보고 내린 판단과 같았나요?")
            st.button("다시 가리기", on_click=_reset_reveal, width="stretch")


def _rgba(hex_color: str, a: float) -> str:
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return f"rgba({r},{g},{b},{a})"


# ---------------------------------------------------------------- ⑤ 후보 탐색 (A안 확장)


def _w_key(kind, group, label):
    return f"w|{kind}|{group}|{label}"


def _reset_weights(kind, group):
    for label, v in sc.default_weights(kind, group).items():
        st.session_state[_w_key(kind, group, label)] = v


def _send_to_blind(kind, ids, min_s):
    st.session_state["blind_kind"] = kind
    st.session_state[f"blind_sel_{kind}"] = list(ids)[:3]
    if kind == "타자":
        st.session_state["blind_min_ab"] = int(min(max(min_s, 1), 80))
    else:
        st.session_state["blind_min_ip"] = int(min(max(min_s, 1), 40))
    st.session_state["revealed"] = False
    st.session_state["page"] = P_BLIND


def _scout_radar(pct_row, strong, weak, dark=False):
    axes = list(pct_row.index)
    vals = [float(pct_row[a]) for a in axes]
    line = ui.LIME if dark else C1
    grid = "rgba(255,255,255,.22)" if dark else "#e3e6dd"
    colors = [GOOD if a in strong else BAD if a in weak else line for a in axes]
    if dark:
        colors = ["#8fe3a8" if a in strong else "#ff8f84" if a in weak else line for a in axes]
    sizes = [12 if a in strong or a in weak else 7 for a in axes]
    labels = [f"<b>{a}</b>" if a in strong or a in weak else a for a in axes]
    fig = go.Figure(go.Scatterpolar(
        r=vals + vals[:1], theta=labels + labels[:1], fill="toself", fillcolor=_rgba(line, 0.22 if dark else 0.14),
        line=dict(color=line, width=2), marker=dict(size=sizes + sizes[:1], color=colors + colors[:1],
                                                     line=dict(color=ui.G800 if dark else "white", width=1.5)),
        hovertemplate="%{theta}: 백분위 %{r:.0f}<extra></extra>", showlegend=False))
    fig.update_layout(polar=dict(bgcolor="rgba(0,0,0,0)",
                                 radialaxis=dict(range=[0, 100], tickvals=[50, 100], showticklabels=False, gridcolor=grid,
                                                 linecolor=grid),
                                 angularaxis=dict(gridcolor=grid, linecolor=grid,
                                                  tickfont=dict(color="#e8efe6" if dark else INK, size=11))),
                      height=300, margin=dict(l=60, r=60, t=20, b=20))
    return fig


def page_scout():
    ui.page_head("SCOUTING BOARD", "포지션별 후보 탐색", "포지션을 고르고, 내가 중요하게 보는 기록에 가중치를 줘서 검토할 순서를 정합니다. "
                 "선수를 자동으로 뽑는 기능이 아니라 '어떤 선수부터 볼지' 정하는 도구입니다.")

    ctrl = st.container(key="card-controls")
    top = ctrl.columns([1, 3])
    kind = top[0].radio("대상", ["타자", "투수"], horizontal=True, key="sc_kind")
    groups = sc.HITTER_POSITIONS if kind == "타자" else sc.PITCHER_ROLES
    group = top[1].radio("포지션" if kind == "타자" else "역할(추정)", groups, horizontal=True, key=f"sc_group_{kind}",
                         format_func=lambda g: g if g in ("전체", "선발 성향", "구원 성향") else f"{g} {sc.POS_KO[g]}")
    c = ctrl.columns([2, 1, 1])
    if kind == "타자":
        min_s = c[0].slider("최소 타수", 1, 80, pa.DEFAULT_MIN_AB, key="sc_min_ab",
                            help="이보다 적게 친 선수는 목록에서 뺍니다 (소표본 선수가 위로 올라오는 것 방지).")
    else:
        min_s = c[0].slider("최소 투구 이닝", 1, 40, pa.DEFAULT_MIN_OUTS // 3, key="sc_min_ip")
    show_n = c[1].selectbox("보여 줄 인원", [10, 20, 50, "전체"], key="sc_n")
    show_names = not c[2].toggle("블라인드 모드", value=True, key="sc_blind",
                                 help="켜 두면 익명 번호만 보입니다. 끄면 이름·소속이 나옵니다.")
    if kind == "투수":
        ctrl.caption("CSV에 선발/구원 구분이 없어 경기당 3이닝 이상 던진 투수를 '선발 성향'으로 추정했습니다.")
    elif group != "전체":
        ctrl.caption("여러 포지션을 소화한 선수(예: '3B, SS')는 해당 포지션 목록 모두에 나옵니다.")

    # 가중치 (A안 슬라이더)
    labels = [m[0] for m in sc.metrics_for(kind)]
    defaults = sc.default_weights(kind, group)
    for lb in labels:
        st.session_state.setdefault(_w_key(kind, group, lb), defaults[lb])

    base = hitters if kind == "타자" else pitchers
    base = bc.assign_anon_ids(base, "H" if kind == "타자" else "P",
                              st.session_state["anon_seed"] + (0 if kind == "타자" else 1))
    pool = sc.filter_pool(base, kind, group, min_s)

    labels_w = labels
    with st.expander("나만의 스카우팅 기준 — 기록별 가중치 조절", expanded=False):
        st.caption("슬라이더 값의 비율대로 반영됩니다(합계 자동 환산). 0이면 반영하지 않습니다. 포지션마다 따로 저장됩니다.")
        wc = st.columns(4)
        for i, (label, col, higher, desc) in enumerate(sc.metrics_for(kind)):
            wc[i % 4].slider(label, 0, 50, step=5, key=_w_key(kind, group, label), help=desc)
        st.button("기본값으로", on_click=_reset_weights, args=(kind, group))
    weights = {lb: st.session_state[_w_key(kind, group, lb)] for lb in labels_w}
    wsum = sum(weights.values())

    if len(pool) == 0:
        st.info("조건에 맞는 선수가 없습니다. 최소 표본 기준을 낮추거나 다른 포지션을 골라 보세요.")
        return
    if wsum == 0:
        st.warning("가중치가 모두 0입니다. 하나 이상 올려 주세요.")
        return

    order, pct = sc.ranked(pool, kind, weights)
    n_show = len(order) if show_n == "전체" else int(show_n)
    view = order.head(n_show).copy()
    view.insert(0, "순서", range(1, len(view) + 1))

    if kind == "타자":
        cols = ["타율_계산", "약식_출루율", "홈런", "타점", "득점", "도루", "타수"]
        rename = {"타율_계산": "타율", "약식_출루율": "출루율(약식)"}
        cfg = {"타율": st.column_config.NumberColumn(format="%.3f"),
               "출루율(약식)": st.column_config.NumberColumn(format="%.3f")}
    else:
        cols = ["평균자책점", "WHIP", "이닝_표기", "삼진", "볼넷", "역할_추정"]
        rename = {"이닝_표기": "이닝", "삼진": "탈삼진", "역할_추정": "역할(추정)"}
        cfg = {"평균자책점": st.column_config.NumberColumn(format="%.2f"),
               "WHIP": st.column_config.NumberColumn(format="%.2f")}
    ident = ["익명번호"] + (["이름", "소속", "포지션"] if show_names else ["포지션"] if kind == "타자" else [])
    tbl = view[["순서"] + ident + ["기준점수"] + cols].rename(columns=rename)
    cfg["기준점수"] = st.column_config.ProgressColumn("기준 점수", min_value=0, max_value=100, format="%.0f",
                                                     help="내가 정한 가중치로 계산한 가중 평균 백분위 (50 = 비교 대상의 가운데)")

    # 선택 상태는 목록(아래) 위젯 키에서 먼저 읽어 위쪽 상세 카드에 반영
    tbl_key = f"sc_tbl_{kind}_{group}"
    prev = st.session_state.get(tbl_key)
    try:
        sel_rows = [i for i in prev["selection"]["rows"] if i < len(view)] if prev else []
    except (KeyError, TypeError):
        sel_rows = []

    idx = view.index[sel_rows[0] if sel_rows else 0]
    r, prow = order.loc[idx], pct.loc[idx]
    rank = list(order.index).index(idx) + 1
    info = sc.auto_summary(r, prow, kind, group, rank, len(order), min_s)
    strong, weak = sc.strengths_weaknesses(prow)
    pos_txt = r.get("포지션", "") if kind == "타자" else r["역할_추정"]
    pos_ko = " · ".join(sc.POS_KO.get(p, p) for p in str(pos_txt).split(", ")) if kind == "타자" else "투수"

    c1, c2 = st.columns([1, 1.35])
    with c1.container(key="dark-card-player"):
        st.markdown(f'<div style="display:flex;justify-content:space-between"><span class="fl-eyebrow">◈ PLAYER CARD</span>'
                    f'<span class="fl-tag" style="background:transparent;border:1px solid {ui.LIME};color:{ui.LIME}">'
                    f'{rank} / {len(order)}</span></div>'
                    f'<div style="font-size:2.1rem;font-weight:900;margin-top:.3rem">{ui.esc(r["익명번호"])}</div>'
                    f'<div style="opacity:.85">{ui.esc(pos_txt)} / {ui.esc(pos_ko)}</div>'
                    + (f'<div style="opacity:.85;margin-top:.2rem">{ui.esc(r["이름"])} · {ui.esc(r["소속"])}</div>' if show_names else "")
                    + f'<div style="display:flex;align-items:flex-end;gap:.6rem;margin-top:.6rem">'
                    f'<span class="fl-eyebrow">기준 점수</span></div>'
                    f'<div class="mono" style="font-size:3rem;font-weight:700;color:{ui.LIME};line-height:1">'
                    f'{r["기준점수"]:.0f}</div>', unsafe_allow_html=True)
        show(_scout_radar(prow, strong, weak, dark=True))
        st.markdown('<div style="font-size:.75rem;opacity:.75">기준 점수 = 내 가중치로 낸 백분위 평균 · 등급 아님</div>',
                    unsafe_allow_html=True)
    with c2.container(key="card-player-bars"):
        st.markdown('<div class="fl-eyebrow">RECORD ANALYSIS</div><h3 style="margin:.1rem 0 .2rem">기록 분석</h3>'
                    f'<div class="fl-desc" style="font-size:.85rem">숫자 = {sc.POS_KO.get(group, group)} 비교 대상 '
                    f'{len(order)}명 안 백분위 (50 = 가운데) · 아래 줄 = 원래 기록</div>', unsafe_allow_html=True)
        bars = []
        for label, col, higher, _ in sc.metrics_for(kind):
            color = GOOD if label in strong else BAD if label in weak else None
            bars.append(ui.bar(label, prow[label], ms.raw_text(r, col), color))
        half = (len(bars) + 1) // 2
        b1, b2 = st.columns(2)
        b1.markdown("".join(bars[:half]), unsafe_allow_html=True)
        b2.markdown("".join(bars[half:]), unsafe_allow_html=True)
        st.caption(f"표본: {info['sample']}")

    d1, d2 = st.columns([1.35, 1])
    with d1.container(key="card-bench"):
        st.markdown(f'<div style="display:flex;justify-content:space-between;align-items:flex-end">'
                    f'<div><div class="fl-eyebrow">POSITION BENCHMARK</div><h3 style="margin:.1rem 0 .3rem">같은 포지션에서 보면</h3></div>'
                    f'<span class="fl-desc">{ui.esc(sc.POS_KO.get(group, group))} · {len(pool)}명</span></div>',
                    unsafe_allow_html=True)
        table(sc.position_benchmark(r, pool, kind))
        st.caption("현재 최소 표본을 넘은 같은 포지션(역할) 선수들의 중앙값입니다. 분모가 0인 기록은 제외합니다.")
    with d2.container(key="tint-notes"):
        st.markdown(f'<div class="fl-eyebrow">SCOUT NOTES</div><h3 style="margin:.1rem 0 .3rem">자동 요약 · 스카우트 수첩</h3>'
                    f'<div style="font-size:.92rem;margin-bottom:.4rem">{ui.esc(info["summary"])}</div>'
                    + "".join(f'<div style="font-size:.88rem"><span style="color:{GOOD}">●</span> 강점 · {ui.esc(m)} ({t})</div>'
                              for m, t in info["strengths"])
                    + ("".join(f'<div style="font-size:.88rem"><span style="color:{BAD}">●</span> 약점 · {ui.esc(m)} ({t})</div>'
                               for m, t in info["weaknesses"])
                       or '<div style="font-size:.88rem;color:#5b6a61">● 비교 대상 중앙값 아래인 기록 없음</div>'),
                    unsafe_allow_html=True)
        for ctext in info["cautions"]:
            st.markdown(f'<div class="fl-warn" style="margin-top:.4rem;font-size:.85rem">{ui.esc(ctext)}</div>',
                        unsafe_allow_html=True)
        notes = st.session_state.setdefault("scout_notes", {})
        note = st.text_area(f"{r['익명번호']} 판단 기록", value=notes.get(r["선수키"], ""), height=80,
                            placeholder="기용할 이유나 더 확인할 점을 적어 두세요 (이 세션에만 저장)",
                            key=f"note_{r['선수키']}")
        notes[r["선수키"]] = note
        st.caption("규칙으로 만든 요약입니다 (AI·영입 권고 없음).")

    with st.container(key="card-list"):
        h1, h2 = st.columns([2, 1.2], vertical_alignment="bottom")
        h1.markdown(f'<div class="fl-eyebrow">CANDIDATE LIST</div><h3 style="margin:.1rem 0 0">선수 목록 · '
                    f'{len(pool)}</h3>', unsafe_allow_html=True)
        picked = [view.iloc[i]["익명번호"] for i in sel_rows][:3]
        if len(picked) >= 2:
            h2.button(f"선택한 {len(picked)}명 블라인드 비교 →", type="primary", width="stretch",
                      on_click=_send_to_blind, args=(kind, picked, min_s))
        else:
            h2.caption("행을 누르면 위 카드가 바뀝니다 · 2~3명을 고르면 블라인드 비교로 보낼 수 있습니다.")
        try:
            st.dataframe(tbl, hide_index=True, width="stretch", column_config=cfg, key=tbl_key,
                         on_select="rerun", selection_mode="multi-row", height=min(38 + 35 * len(tbl), 560))
        except TypeError:
            st.dataframe(tbl, hide_index=True, use_container_width=True, column_config=cfg)
        st.caption("기준 점수는 등급이나 능력 평가가 아닙니다. 가중치를 바꾸면 순서도 바뀝니다. "
                   + ("수비·주루 세부 기록은 CSV에 없어 반영되지 않습니다." if kind == "타자"
                      else "구속·구종 같은 투구 세부 기록은 CSV에 없어 반영되지 않습니다."))


# ---------------------------------------------------------------- 지명 미션
LETTERS = ["A", "B", "C"]


def _new_mission(seed=None):
    st.session_state["mission_seed"] = secrets.randbelow(100000) if seed is None else seed
    st.session_state["mission_pick"] = None
    st.session_state["friend_pick"] = None


def _pick(letter):
    st.session_state["mission_pick"] = letter


def _join():
    parsed = ms.parse_code(st.session_state.get("join_code", ""))
    if not parsed:
        st.session_state["join_error"] = True
        return
    st.session_state["join_error"] = False
    idx, seed, pick = parsed
    st.session_state["mission_sit"] = idx
    _new_mission(seed)
    st.session_state["friend_pick"] = pick


def page_mission():
    if "mission_seed" not in st.session_state:
        _new_mission()
    st.session_state.setdefault("mission_sit", 0)

    h1, h2 = st.columns([1.6, 2], vertical_alignment="bottom")
    with h1:
        ui.page_head("DRAFT ROOM", "블라인드 지명 미션")
    with h2:
        x1, x2, x3 = st.columns([1, 2, 0.9], vertical_alignment="bottom")
        with x1.popover("친구와 지명", width="stretch"):
            st.markdown("**같은 후보로 친구와 대결**")
            st.caption("미션 코드가 같으면 누구나 같은 후보 3명을 받습니다. 지명한 뒤 나오는 결과 코드를 친구에게 보내면, "
                       "친구는 그 코드로 참가해 같은 후보 중 한 명을 고르고 두 선택을 비교할 수 있습니다.")
            st.code(ms.make_code(st.session_state["mission_sit"], st.session_state["mission_seed"]), language=None)
            st.text_input("코드로 참가", key="join_code", placeholder="예: 1-04821 또는 1-04821-B")
            st.button("참가", on_click=_join, width="stretch")
            if st.session_state.get("join_error"):
                st.error("코드 형식이 맞지 않습니다. 예: 1-04821")
        x2.selectbox("상황 선택", range(len(ms.SITUATIONS)), key="mission_sit",
                     format_func=lambda i: ms.SITUATIONS[i].title, on_change=lambda: _new_mission(st.session_state["mission_seed"]))
        x3.button("새 후보", on_click=_new_mission, width="stretch")

    sit_idx, seed = st.session_state["mission_sit"], st.session_state["mission_seed"]
    sit = ms.SITUATIONS[sit_idx]
    base = anon(sit.kind)
    pool = ms.pool_for(sit, base, base)
    if len(pool) < 3:
        st.info("이 상황에 맞는 후보가 3명보다 적습니다. 데이터를 확인해 주세요.")
        return
    cand = ms.draw_candidates(pool, sit, seed)
    pct = ms.percentiles(pool, sit)
    score = ms.situation_score(pct, sit)
    pick = st.session_state.get("mission_pick")
    friend = st.session_state.get("friend_pick")

    with st.container(key="dark-situation"):
        a, b = st.columns([3, 1.1], vertical_alignment="center")
        a.markdown(f'<div class="fl-eyebrow">GAME SITUATION · 미션 {ms.make_code(sit_idx, seed)}</div>'
                   f'<div class="fl-title">{ui.esc(sit.title)}</div><div class="fl-desc">{ui.esc(sit.desc)}</div>',
                   unsafe_allow_html=True)
        b.markdown(f'<div class="fl-score"><div><div class="s">{ui.esc(sit.inning)}</div>'
                   f'<div class="n">{ui.esc(sit.score)}</div><div class="s">우리 팀 : 상대 팀</div></div>'
                   f'{ui.diamond(sit.runners)}</div>', unsafe_allow_html=True)

    if friend and not pick:
        st.markdown(f'<div class="fl-note">친구의 결과 코드로 참가했습니다. 친구의 선택은 <b>내가 지명한 뒤</b> 공개됩니다.</div>',
                    unsafe_allow_html=True)
        st.write("")

    unit = "타수" if sit.kind == "타자" else "이닝"
    cols = st.columns(3)
    for i, (col, idx) in enumerate(zip(cols, cand)):
        r, L = pool.loc[idx], LETTERS[i]
        chosen = pick == L
        with col.container(key=f"{'tint' if chosen else 'card'}-cand-{i}"):
            pos = r.get("포지션", "") if sit.kind == "타자" else r["역할_추정"]
            st.markdown(f'<div style="display:flex;justify-content:space-between"><span class="fl-eyebrow">CANDIDATE {L}</span>'
                        f'<span class="fl-tag">{ui.esc(pos)}</span></div>'
                        f'<div style="font-size:1.9rem;font-weight:900;color:{ui.G900};margin-top:.2rem">{ui.esc(r["익명번호"])}</div>'
                        f'<div class="fl-desc" style="font-size:.88rem">{ui.esc(ms.sample_text(r, sit.kind))}</div>'
                        + "".join(ui.bar(lb, pct.loc[idx, lb], ms.raw_text(r, col_),
                                         GOOD if pct.loc[idx, lb] == pct.loc[cand, lb].max() else None)
                                  for lb, col_, _, _ in sit.metrics),
                        unsafe_allow_html=True)
            if pick:
                tags = (["내 지명"] if chosen else []) + (["친구 지명"] if friend == L else [])
                st.markdown(f'<div style="border-top:1px solid {ui.LINE};padding-top:.5rem;margin-top:.2rem">'
                            f'<b>{ui.esc(r["이름"])}</b> · {ui.esc(r["소속"])}'
                            + "".join(f' <span class="fl-tag">{t}</span>' for t in tags) + "</div>",
                            unsafe_allow_html=True)
            else:
                st.button("이 선수 지명", key=f"pick_{L}", type="primary", on_click=_pick, args=(L,), width="stretch")

    st.caption(f"숫자 = 이 상황 후보군({len(pool)}명, 최소 {sit.min_sample}{unit} 이상) 안 백분위, 아래 줄 = 원래 기록. "
               "초록 막대 = 세 후보 중 그 항목 1위. 후보 셋은 서로 강점이 다르도록 뽑힙니다.")

    if not pick:
        return

    st.write("")
    with st.container(key="card-result"):
        wtxt = " · ".join(f"{lb} {w}" for lb, _, _, w in sit.metrics)
        best = LETTERS[int(np.argmax([score[i] for i in cand]))]
        mine = pool.loc[cand[LETTERS.index(pick)]]
        st.markdown(f'<div class="fl-eyebrow">DRAFT RESULT</div><h3 style="margin:.1rem 0 .4rem">지명 결과</h3>'
                    f'<div>내 선택: <b>{pick} · {ui.esc(mine["익명번호"])}</b> ({ui.esc(mine["이름"])}, {ui.esc(mine["소속"])})</div>',
                    unsafe_allow_html=True)
        if friend:
            same = "같은 선택이에요!" if friend == pick else "서로 다른 선택 — 왜 그렇게 골랐는지 이야기해 보세요."
            st.markdown(f"친구 선택: **{friend}** · {same}")
        rows = []
        for lb, col_, _, w in sit.metrics:
            rows.append({"기록": f"{lb} (가중치 {w})",
                         **{f"{L} · {pool.loc[i, '익명번호']}": f"{pct.loc[i, lb]:.0f}  ·  {ms.raw_text(pool.loc[i], col_)}"
                            for L, i in zip(LETTERS, cand)}})
        rows.append({"기록": "이 상황 기준 점수",
                     **{f"{L} · {pool.loc[i, '익명번호']}": f"{score[i]:.0f}" for L, i in zip(LETTERS, cand)}})
        rows.append({"기록": "표본",
                     **{f"{L} · {pool.loc[i, '익명번호']}": ms.sample_text(pool.loc[i], sit.kind) for L, i in zip(LETTERS, cand)}})
        table(pd.DataFrame(rows))
        st.markdown(f'<div class="fl-note">이 미션이 쓴 기준({wtxt})으로는 <b>{best}</b>의 점수가 가장 높습니다. '
                    f'하지만 기준을 바꾸면 답도 달라집니다 — <b>정답은 없고</b>, 어떤 기록을 더 믿었는지가 중요합니다.</div>',
                    unsafe_allow_html=True)
        st.write("")
        r1, r2, r3 = st.columns([1.3, 1, 1], vertical_alignment="bottom")
        r1.text_input("결과 코드 (친구에게 보내기)", value=ms.make_code(sit_idx, seed, pick), disabled=True,
                      key=f"rc_{sit_idx}_{seed}_{pick}")
        r2.button("같은 후보로 다시", on_click=_new_mission, args=(seed,), width="stretch")
        r3.button("다음 미션 →", type="primary", on_click=_new_mission, width="stretch")

    hist = st.session_state.setdefault("mission_history", [])
    key = ms.make_code(sit_idx, seed, pick)
    if not hist or hist[-1]["코드"] != key:
        hist.append({"코드": key, "상황": sit.title, "내 선택": f"{pick} · {mine['익명번호']}",
                     "기준 점수 1위": best, "친구": friend or "-"})
    if len(hist) > 1:
        with st.expander(f"이번 세션 지명 기록 ({len(hist)}건)"):
            table(pd.DataFrame(hist[::-1]))


{P_HOME: page_main, P_SCOUT: page_scout, P_MISSION: page_mission, P_BLIND: page_blind,
 P_TEAM: page_team, P_REL: page_reliability}[page]()

st.markdown(
    f'<div class="fl-foot"><div class="in"><div class="fl-logo" style="color:#fff">{ui.LOGO_SVG}FrontLens</div>'
    '<p>데이터 · KBSA(대한야구소프트볼협회) 2026 대학야구 시즌 합계 기록 (타자 795명 · 투수 481명 · 50개 대학)</p>'
    '<p>선수를 자동으로 선발하거나 등급을 매기지 않습니다. 비교와 판단을 돕는 발표용 프로젝트입니다.</p></div></div>',
    unsafe_allow_html=True)
