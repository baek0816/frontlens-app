"""화면 공통 스타일과 작은 부품들 (짙은 초록 + 크림 톤)."""
from __future__ import annotations

import html

import streamlit as st

# 색
G900, G800, G700, G600 = "#173e32", "#1f4535", "#2b5a45", "#2e7d4f"
CREAM, TINT, LINE = "#f5f4ee", "#e8ece0", "#dde2d5"
INK, INK2, LIME = "#18241e", "#5b6a61", "#c8e27a"
# 차트 범주색 (검증 통과: 초록·주황·보라) + 보조 회색
C1, C2, C3 = "#2e7d4f", "#e07a1f", "#6a4ce2"
MUTED = "#b9bfb4"
GOOD, BAD = "#2e7d4f", "#d1453b"

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;700;900&family=JetBrains+Mono:wght@500;700&display=swap');
html, body, .stApp, .stApp p, .stApp li, .stApp label, .stApp input, .stApp textarea, .stApp button,
.stApp h1, .stApp h2, .stApp h3, .stApp h4, [data-testid="stMarkdownContainer"] {{
  font-family: "Noto Sans KR", Pretendard, system-ui, sans-serif; }}
[data-testid="stIconMaterial"] {{ font-family: "Material Symbols Rounded" !important; }}
.stApp {{ background: {CREAM}; }}
/* Streamlit 맨 위 막대(헤더)가 상단 탭을 덮어 클릭을 가로채지 않게: 숨기고, 남아 있어도 클릭이 통과하게 */
header[data-testid="stHeader"], .stApp > header {{ display: none !important; }}
header, header *, [data-testid="stDecoration"] {{ pointer-events: none !important; }}
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], [data-testid="collapsedControl"] {{ display: none; }}
.block-container {{ padding-top: 1rem; max-width: 1180px; }}
h1, h2, h3 {{ color: {G900}; letter-spacing: -.5px; }}
.mono {{ font-family: "JetBrains Mono", ui-monospace, monospace; }}
[data-testid="stMetricValue"] {{ font-family: "JetBrains Mono", monospace; color: {G900}; }}
[data-testid="stMetricLabel"] p {{ color: {INK2}; }}

/* 상단 내비 */
.st-key-fl-nav {{ background: #fff; border: 1px solid {LINE}; border-radius: 14px; padding: .2rem 1rem; margin-bottom: 1.2rem; }}
.st-key-fl-nav div[role="radiogroup"] {{ gap: 0 .15rem; flex-wrap: wrap; }}
.st-key-fl-nav [role="radiogroup"] label {{ padding: .5rem .6rem .45rem; margin: 0 !important; border-bottom: 3px solid transparent; cursor: pointer; }}
.st-key-fl-nav [role="radiogroup"] label * {{ cursor: pointer; }}
/* 원형 표시 숨기기 (Streamlit 1.6x: stRadioOption / 이전: baseweb) */
.st-key-fl-nav label[data-testid="stRadioOption"] > div > div:first-child,
.st-key-fl-nav label[data-baseweb="radio"] > div:first-child {{ display: none !important; }}
.st-key-fl-nav [role="radiogroup"] label p {{ font-weight: 600; color: {INK2}; font-size: .95rem; white-space: nowrap; }}
.st-key-fl-nav label[data-selected="true"], .st-key-fl-nav label[data-baseweb="radio"]:has(input:checked) {{ border-bottom-color: {G800}; }}
.st-key-fl-nav label[data-selected="true"] p, .st-key-fl-nav label[data-baseweb="radio"]:has(input:checked) p {{ color: {G900}; font-weight: 800; }}
.st-key-fl-nav [role="radiogroup"] label:hover p {{ color: {G900}; }}
.fl-logo {{ display:flex; align-items:center; gap:.5rem; font-weight: 900; font-size: 1.35rem; color: {G900}; letter-spacing: -.5px; white-space: nowrap; }}
.fl-logo svg {{ flex: none; }}
.fl-season {{ text-align:right; font-weight:700; color:{G900}; padding-top:.7rem; font-size:.9rem; white-space:nowrap; }}

/* 글자 부품 */
.fl-eyebrow {{ font-family: "JetBrains Mono", monospace; font-size: .72rem; letter-spacing: .18em; color: {G600}; font-weight: 700; text-transform: uppercase; }}
.fl-title {{ font-size: 2rem; font-weight: 900; color: {G900}; letter-spacing: -1px; margin: .1rem 0 .2rem; line-height: 1.2; }}
.fl-desc {{ color: {INK2}; margin-bottom: .6rem; }}
.fl-chip {{ display:inline-block; border:1px solid {LINE}; background:#fff; border-radius:8px; padding:.15rem .55rem; font-size:.8rem; color:{INK}; margin:.15rem .3rem .15rem 0; }}
.fl-tag {{ display:inline-block; background:{TINT}; color:{G800}; border-radius:6px; padding:.05rem .45rem; font-family:"JetBrains Mono",monospace; font-size:.75rem; font-weight:700; }}

/* 카드: key가 card로 시작하는 컨테이너 */
[class*="st-key-card"] {{ background: #fff; border: 1px solid {LINE} !important; border-radius: 14px; padding: 1.1rem 1.2rem !important; }}
[class*="st-key-tint"] {{ background: {TINT}; border: 1px solid {LINE} !important; border-radius: 14px; padding: 1.1rem 1.2rem !important; }}
[class*="st-key-dark"] {{ background: {G800}; border-radius: 14px; padding: 1.3rem 1.5rem !important;
   background-image: repeating-linear-gradient(120deg, rgba(255,255,255,.025) 0 2px, transparent 2px 14px); }}
[class*="st-key-dark"] * {{ color: #f1f4ec; }}
[class*="st-key-dark"] .fl-eyebrow {{ color: {LIME}; }}
[class*="st-key-dark"] .fl-title {{ color: #fff; }}
[class*="st-key-dark"] .fl-desc {{ color: #d5dfd4; }}
[class*="st-key-dark"] button[kind="secondary"] {{ background: transparent; border-color: #9fb3a6; }}
[class*="st-key-dark"] button[kind="secondary"] p {{ color: #fff; }}
[class*="st-key-dark"] button[kind="primary"] {{ background: {LIME}; border-color: {LIME}; }}
[class*="st-key-dark"] button[kind="primary"] p {{ color: {G900}; font-weight: 800; }}

/* 버튼 */
button[kind="primary"] {{ background: {G800}; border-color: {G800}; border-radius: 10px; }}
button[kind="primary"]:hover {{ background: {G700}; border-color: {G700}; }}
button[kind="secondary"] {{ border-radius: 10px; border-color: {LINE}; }}

/* 안내 상자 */
.fl-note {{ background:#fff; border:1px solid {LINE}; border-left:4px solid {G600}; padding:.7rem 1rem; border-radius:10px; font-size:.92rem; }}
.fl-warn {{ background:#fff8ee; border:1px solid #f0dcc0; border-left:4px solid {C2}; padding:.7rem 1rem; border-radius:10px; font-size:.92rem; }}

/* 백분위 막대 + 원래 기록 */
.fl-bar {{ margin:.55rem 0 .7rem; }}
.fl-bar .top {{ display:flex; justify-content:space-between; font-size:.92rem; }}
.fl-bar .top b {{ font-family:"JetBrains Mono",monospace; color:{G900}; }}
.fl-bar .track {{ height:7px; background:{TINT}; border-radius:4px; margin:.3rem 0 .25rem; overflow:hidden; }}
.fl-bar .fill {{ height:100%; border-radius:4px; background:#8aa596; }}
.fl-bar .raw {{ font-size:.78rem; color:{INK2}; }}

/* 스코어보드 */
.fl-score {{ border:1px solid rgba(255,255,255,.35); border-radius:12px; padding:.7rem 1rem; display:flex; gap:1rem; align-items:center; justify-content:center; }}
.fl-score .n {{ font-family:"JetBrains Mono",monospace; font-size:2.1rem; font-weight:700; color:{LIME} !important; line-height:1.1; }}
.fl-score .s {{ font-size:.78rem; color:#cfdacd !important; }}
</style>
"""

LOGO_SVG = f"""<svg width="30" height="30" viewBox="0 0 32 32" aria-hidden="true">
<rect x="4" y="4" width="24" height="24" rx="3" transform="rotate(45 16 16)" fill="{G800}"/>
<circle cx="16" cy="16" r="6.2" fill="none" stroke="{LIME}" stroke-width="2.2"/>
<line x1="20.3" y1="20.3" x2="24" y2="24" stroke="{LIME}" stroke-width="2.4" stroke-linecap="round"/></svg>"""


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def esc(s) -> str:
    return html.escape(str(s))


def page_head(eyebrow: str, title: str, desc: str = "") -> None:
    st.markdown(f'<div class="fl-eyebrow">{esc(eyebrow)}</div><div class="fl-title">{esc(title)}</div>'
                + (f'<div class="fl-desc">{desc}</div>' if desc else ""), unsafe_allow_html=True)


def bar(label: str, value: float, raw: str = "", color: str | None = None) -> str:
    v = 0 if value != value else max(0, min(100, value))
    style = f' style="width:{v:.0f}%' + (f';background:{color}' if color else "") + '"'
    return (f'<div class="fl-bar"><div class="top"><span>{esc(label)}</span><b>{v:.0f}</b></div>'
            f'<div class="track"><div class="fill"{style}></div></div>'
            + (f'<div class="raw">{esc(raw)}</div>' if raw else "") + "</div>")


def diamond(runners: tuple) -> str:
    """주자 상황 그림 (1루·2루·3루)."""
    pos = {0: (34, 20), 1: (20, 6), 2: (6, 20)}   # 1루(오른쪽), 2루(위), 3루(왼쪽)
    out = ['<svg width="44" height="40" viewBox="0 0 40 34" aria-label="주자 상황">']
    for i, (x, y) in pos.items():
        fill = LIME if runners[i] else "none"
        out.append(f'<rect x="{x - 5}" y="{y - 5}" width="10" height="10" transform="rotate(45 {x} {y})" '
                   f'fill="{fill}" stroke="{LIME}" stroke-width="1.6"/>')
    out.append("</svg>")
    return "".join(out)
