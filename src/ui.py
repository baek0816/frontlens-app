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
.stApp {{ background: #ffffff; }}
[data-testid="stMain"], .stApp {{ overflow-x: clip; }}
/* Streamlit 맨 위 막대(헤더)가 상단 탭을 덮어 클릭을 가로채지 않게: 숨기고, 남아 있어도 클릭이 통과하게 */
header[data-testid="stHeader"], .stApp > header {{ display: none !important; }}
header, header *, [data-testid="stDecoration"] {{ pointer-events: none !important; }}
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], [data-testid="collapsedControl"] {{ display: none; }}
.block-container, [data-testid="stMainBlockContainer"] {{ padding: 0 1.5rem !important; max-width: 1180px; }}
h1, h2, h3 {{ color: {G900}; letter-spacing: -.5px; }}
.mono {{ font-family: "JetBrains Mono", ui-monospace, monospace; }}
[data-testid="stMetricValue"] {{ font-family: "JetBrains Mono", monospace; color: {G900}; }}
[data-testid="stMetricLabel"] p {{ color: {INK2}; }}

/* 상단 내비 */
.st-key-fl-nav {{ background: transparent; }}
.st-key-fl-nav div[role="radiogroup"] {{ gap: 0 .15rem; flex-wrap: wrap; }}
.st-key-fl-nav [role="radiogroup"] label {{ padding: .9rem .75rem .8rem; margin: 0 !important; border-bottom: 3px solid transparent; cursor: pointer; }}
.st-key-fl-nav [role="radiogroup"] label * {{ cursor: pointer; }}
/* 원형 표시 숨기기 (Streamlit 1.6x: stRadioOption / 이전: baseweb) */
.st-key-fl-nav label[data-testid="stRadioOption"] > div > div:first-child,
.st-key-fl-nav label[data-baseweb="radio"] > div:first-child {{ display: none !important; }}
.st-key-fl-nav [role="radiogroup"] label p {{ font-weight: 600; color: #3b4741; font-size: 1rem; white-space: nowrap; }}
.st-key-fl-nav label[data-selected="true"], .st-key-fl-nav label[data-baseweb="radio"]:has(input:checked) {{ border-bottom-color: {G800}; }}
.st-key-fl-nav label[data-selected="true"] p, .st-key-fl-nav label[data-baseweb="radio"]:has(input:checked) p {{ color: {G600}; font-weight: 800; }}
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
[class*="st-key-card"] {{ background: #fff; border: 1px solid {LINE} !important; border-radius: 20px; padding: 1.1rem 1.2rem !important; }}
[class*="st-key-tint"] {{ background: #f1f5ec; border: 1px solid #e3eadb !important; border-radius: 20px; padding: 1.1rem 1.2rem !important; }}
[class*="st-key-dark"] {{ background: {G800}; border-radius: 20px; padding: 1.3rem 1.5rem !important;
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


/* ── 사이트형 레이아웃: 맨 위 띠, 전체 폭 영역, 큰 섹션 제목 ── */
[class*="st-key-bleed"] {{ width: 100vw !important; max-width: none !important; margin-left: calc(50% - 50vw);
  padding-left: max(1.5rem, calc(50vw - 590px + 1.5rem)) !important; padding-right: max(1.5rem, calc(50vw - 590px + 1.5rem)) !important; }}
.fl-util {{ width: 100vw; margin-left: calc(50% - 50vw); background: {G800}; margin-top: -1rem; }}
.fl-util .in {{ max-width: 1180px; margin: 0 auto; padding: .5rem 1.5rem; display: flex; justify-content: space-between; align-items: center; gap: 1rem; flex-wrap: wrap; line-height: 1.5; }}
.fl-util span.l {{ color: #cfe0c8; font-size: .82rem; }}
.fl-util a {{ color: #fff !important; text-decoration: none !important; font-size: .85rem; font-weight: 600; margin-left: 1.4rem; padding: 0 !important; }}
.fl-util a:hover {{ color: {LIME} !important; }}
.st-key-bleed-nav {{ background: #fff; border-bottom: 1px solid {LINE}; padding-top: .35rem !important; padding-bottom: .35rem !important;
  position: sticky; top: 0; z-index: 990; margin-bottom: 1.2rem; }}
.st-key-bleed-nav .fl-logo {{ font-size: 1.45rem; }}

/* 첫 화면 */
.st-key-bleed-hero {{ min-height: 560px; justify-content: flex-end; padding-top: 3rem !important; padding-bottom: 2.6rem !important;
  margin-top: -2.2rem; background-color: {G900}; background-size: cover; background-position: center; }}
.fl-hero-text .k {{ font-family: "JetBrains Mono", monospace; font-size: .8rem; letter-spacing: .2em; color: {LIME}; font-weight: 700; margin-bottom: .7rem; }}
.fl-hero-text .h1 {{ color: #fff !important; font-size: clamp(2.4rem, 5vw, 4rem); font-weight: 900; line-height: 1.12; letter-spacing: -2px; margin: 0 0 .8rem; padding: 0; }}
.fl-hero-text p {{ color: #e4ece1; font-size: 1.2rem; font-weight: 500; margin: 0 0 1.1rem; max-width: 640px; }}
.stApp .st-key-bleed-hero [data-testid="stBaseButton-primary"], .stApp .st-key-bleed-hero [data-testid="stBaseButton-secondary"] {{
  background: transparent !important; border: 0 !important; padding: 0 !important; min-height: 0 !important; }}
.stApp .st-key-bleed-hero [data-testid="stBaseButton-primary"] p, .stApp .st-key-bleed-hero [data-testid="stBaseButton-secondary"] p {{
  color: #fff !important; font-size: 1.25rem !important; font-weight: 700 !important; display: inline-flex; align-items: center; gap: .8rem; }}
.stApp .st-key-bleed-hero [data-testid="stBaseButton-primary"] p::after, .stApp .st-key-bleed-hero [data-testid="stBaseButton-secondary"] p::after {{
  content: "↗"; display: inline-grid; place-items: center; width: 44px; height: 44px; border-radius: 50%; font-size: 1.1rem; transition: transform .2s; }}
.stApp .st-key-bleed-hero [data-testid="stBaseButton-primary"] p::after {{ background: {LIME}; color: {G900}; }}
.stApp .st-key-bleed-hero [data-testid="stBaseButton-secondary"] p::after {{ border: 2px solid rgba(255,255,255,.7); color: #fff; }}
.stApp .st-key-bleed-hero button:hover p::after {{ transform: translate(2px, -2px); }}
.fl-dots {{ display: flex; gap: .6rem; margin-top: 1.4rem; }}
.fl-dots i {{ width: 52px; height: 3px; background: rgba(255,255,255,.35); }}
.fl-dots i.on {{ background: #fff; }}

/* 섹션 제목 (영문 + 큰 한글) */
.fl-sec {{ margin: 4.2rem 0 1.6rem; }}
.fl-sec .eng {{ font-size: 2.1rem; font-weight: 500; color: {G600}; letter-spacing: -1px; line-height: 1.1; }}
.fl-sec .ttl {{ font-size: clamp(2rem, 4vw, 3.1rem); font-weight: 900; color: {INK}; letter-spacing: -2px; line-height: 1.2; margin: .4rem 0 .5rem; }}
.fl-sec .dsc {{ font-size: 1.1rem; font-weight: 600; color: #4c5852; }}
.fl-sec.sm {{ margin: 1.4rem 0 1.2rem; }}
.fl-sec.sm .eng {{ font-size: 1.5rem; }}
.fl-sec.sm .ttl {{ font-size: clamp(1.8rem, 3.2vw, 2.4rem); }}
.fl-sec.sm .dsc {{ font-size: 1rem; font-weight: 500; }}

/* 기능 타일 */
[class*="st-key-tile-"] {{ min-height: 300px; border-radius: 26px; padding: 1.6rem 1.7rem !important; justify-content: flex-end;
  background-color: {G800}; background-repeat: no-repeat; background-position: right 1.4rem top 1.4rem, 0 0; background-size: 46% auto, cover;
  transition: transform .2s, box-shadow .2s; }}
[class*="st-key-tile-"]:hover {{ transform: translateY(-3px); box-shadow: 0 14px 30px rgba(23,62,50,.25); }}
.fl-tile-art {{ display: none; }}
.fl-tile-text .eng {{ color: #b9d48a; font-size: 1.05rem; font-weight: 600; }}
.fl-tile-text .ttl {{ color: #fff; font-size: 2rem; font-weight: 900; letter-spacing: -1px; line-height: 1.2; }}
.fl-tile-text .dsc {{ color: #d7e2d3; font-size: .95rem; margin-top: .2rem; }}
.stApp [class*="st-key-tile-"] [data-testid="stBaseButton-secondary"] {{ background: transparent !important; border: 0 !important; padding: 0 !important; min-height: 0 !important; }}
.stApp [class*="st-key-tile-"] [data-testid="stBaseButton-secondary"] p {{ color: #fff !important; font-weight: 600; }}
.stApp [class*="st-key-tile-"] [data-testid="stBaseButton-secondary"]:hover p {{ color: {LIME} !important; }}

/* 숫자 카드 */
.fl-numbers {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 1rem; }}
.fl-numbers > div {{ border: 1px solid {LINE}; border-radius: 24px; padding: 1.5rem 1.6rem; background: #fff; }}
.fl-numbers span {{ display: block; color: {G600}; font-weight: 600; font-size: 1rem; }}
.fl-numbers b {{ display: block; color: {INK}; font-size: 2.8rem; font-weight: 900; letter-spacing: -1.5px; line-height: 1.15; margin: .3rem 0 .1rem; }}
.fl-numbers b small {{ font-size: 1.2rem; font-weight: 700; margin-left: .15rem; }}
.fl-numbers em {{ font-style: normal; color: {INK2}; font-size: .9rem; }}

/* 브랜드 띠 + 메시지 */
.st-key-bleed-band {{ background: {G800}; margin-top: 4.5rem; padding-top: 1.6rem !important; padding-bottom: 1.6rem !important; }}
.fl-band {{ text-align: center; font-size: clamp(3rem, 9vw, 6.2rem); font-weight: 800; letter-spacing: -2px; line-height: 1.1;
  color: transparent; -webkit-text-stroke: 2px #ffffff; font-family: "Noto Sans KR", sans-serif; }}
.fl-band span {{ color: {LIME}; -webkit-text-stroke: 0; }}
.st-key-bleed-message {{ margin-top: -1rem; padding-top: 3.2rem !important; padding-bottom: 3.2rem !important;
  background: linear-gradient(100deg, #0d231b 30%, rgba(13,35,27,.55)), radial-gradient(circle at 80% 40%, #3f7a5c, #0d231b 60%); }}
.fl-msg .h2 {{ color: #fff !important; font-size: clamp(1.6rem, 3vw, 2.2rem); font-weight: 800; letter-spacing: -1px; margin: 0 0 .5rem; padding: 0; }}
.fl-msg p {{ color: #dfe8dc; font-size: 1.1rem; margin: 0 0 .6rem; }}
.stApp .st-key-bleed-message [data-testid="stBaseButton-secondary"] {{ background: #fff !important; border-radius: 999px !important; padding: .6rem 1.4rem !important; border: 0 !important; }}
.stApp .st-key-bleed-message [data-testid="stBaseButton-secondary"] p {{ color: {G900} !important; font-weight: 700; }}

/* 아이콘 카드 */
.fl-icons {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 1rem; }}
.fl-icons > div {{ background: #f1f5ec; border-radius: 24px; padding: 1.5rem 1.6rem 1.7rem; }}
.fl-icons i {{ display: block; width: 44px; height: 44px; color: {G700}; margin-bottom: 1.4rem; }}
.fl-icons b {{ display: block; color: {G900}; font-size: 1.3rem; font-weight: 800; }}
.fl-icons span {{ color: #3b4741; font-size: .98rem; }}

/* 목록 (공지사항형) */
.fl-list {{ margin-top: 4rem; border-top: 2px solid {INK}; }}
.fl-list .hd {{ display: flex; justify-content: space-between; align-items: baseline; padding: 1.1rem .2rem .6rem; }}
.fl-list .hd .h3 {{ margin: 0; padding: 0; font-size: 1.5rem; font-weight: 800; }}
.fl-list .hd span {{ color: {INK2}; font-size: .9rem; }}
.fl-list .row {{ display: flex; gap: 1.2rem; align-items: center; padding: 1rem .2rem; border-bottom: 1px solid {LINE}; }}
.fl-list .row .n {{ font-family: "JetBrains Mono", monospace; color: {G600}; font-weight: 700; }}
.fl-list .row p {{ flex: 1; margin: 0; color: {INK}; font-size: 1rem; }}
.fl-list .row .t {{ color: {INK2}; font-size: .85rem; white-space: nowrap; }}

/* 바닥글 */
.fl-foot {{ width: 100vw; margin-left: calc(50% - 50vw); background: {G900}; margin-top: 5rem; }}
.fl-foot .in {{ max-width: 1180px; margin: 0 auto; padding: 2.6rem 1.5rem 3rem; }}
.fl-foot p {{ color: #b9c9bd; font-size: .88rem; margin: .5rem 0 0; }}

@media (max-width: 900px) {{ .fl-numbers, .fl-icons {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }} }}

/* ── 테마 고정: .streamlit/config.toml이 없거나 컴퓨터가 다크 모드여도 같은 밝은 화면 ── */
:root, .stApp {{ color-scheme: light; }}
.stApp, .stApp [data-testid="stMarkdownContainer"], .stApp [data-testid="stText"] {{ color: {INK}; }}
.stApp h1, .stApp h2, .stApp h3, .stApp h4 {{ color: {G900} !important; }}
.stApp [data-testid="stCaptionContainer"], .stApp [data-testid="stCaptionContainer"] * {{ color: {INK2} !important; }}
.stApp [data-testid="stWidgetLabel"] p, .stApp [data-testid="stWidgetLabel"] {{ color: {INK} !important; }}
.stApp [data-testid="stRadio"] label p, .stApp [data-testid="stCheckbox"] label p {{ color: {INK}; }}
.stApp [data-baseweb="select"] > div, .stApp [data-baseweb="input"], .stApp [data-baseweb="input"] > div,
.stApp [data-baseweb="textarea"], .stApp textarea, .stApp input {{ background: #fff !important; color: {INK} !important; border-color: #d3dacb !important; }}
.stApp [data-baseweb="select"] * {{ color: {INK}; }}
[data-baseweb="popover"] ul, [data-baseweb="popover"] li, [data-baseweb="menu"] {{ background: #fff !important; color: {INK} !important; }}
[data-testid="stPopoverBody"] {{ background: #fff !important; color: {INK} !important; }}
.stApp [data-testid="stExpander"] details {{ background: #fff; border: 1px solid {LINE}; border-radius: 12px; }}
.stApp [data-testid="stExpander"] summary, .stApp [data-testid="stExpander"] summary * {{ color: {INK} !important; }}
.stApp [data-baseweb="slider"] [role="slider"] {{ background: {G800} !important; box-shadow: none !important; }}
.stApp [data-testid="stSliderThumbValue"] {{ color: {G800} !important; }}
/* 버튼: 기본 = 흰 바탕 초록 테두리, 강조 = 초록 */
.stApp [data-testid="stBaseButton-secondary"], .stApp [data-testid="stPopover"] button {{
  background: #fff !important; border: 1px solid #c9d2c0 !important; border-radius: 10px !important; }}
.stApp [data-testid="stBaseButton-secondary"] p, .stApp [data-testid="stPopover"] button p,
.stApp [data-testid="stBaseButton-secondary"] span, .stApp [data-testid="stPopover"] button span {{ color: {G800} !important; font-weight: 600; }}
.stApp [data-testid="stBaseButton-secondary"]:hover, .stApp [data-testid="stPopover"] button:hover {{ border-color: {G800} !important; background: #f6f9f1 !important; }}
.stApp [data-testid="stBaseButton-primary"] {{ background: {G800} !important; border: 1px solid {G800} !important; border-radius: 10px !important; }}
.stApp [data-testid="stBaseButton-primary"] p {{ color: #fff !important; font-weight: 700; }}
.stApp [data-testid="stBaseButton-primary"]:hover {{ background: {G700} !important; }}
.stApp [class*="st-key-dark"] [data-testid="stBaseButton-secondary"] {{ background: transparent !important; border-color: #8fa99a !important; }}
.stApp [class*="st-key-dark"] [data-testid="stBaseButton-secondary"] p {{ color: #fff !important; }}
.stApp [class*="st-key-dark"] [data-testid="stBaseButton-primary"] {{ background: {LIME} !important; border-color: {LIME} !important; }}
.stApp [class*="st-key-dark"] [data-testid="stBaseButton-primary"] p {{ color: {G900} !important; font-weight: 800; }}
.stApp [class*="st-key-dark"] [data-testid="stMarkdownContainer"] {{ color: #f1f4ec; }}

/* 라디오·체크박스·스위치·선택 태그: 설정 파일이 없어도 초록 계열로 */
.stApp [data-testid="stRadioOption"] > div > div:first-child {{ background: #fff !important; border: 2px solid #b4beae !important; box-shadow: none !important; }}
.stApp [data-testid="stRadioOption"] > div > div:first-child > div {{ background: transparent !important; }}
.stApp [data-testid="stRadioOption"]:has(input:checked) > div > div:first-child {{ border: 5px solid {G800} !important; }}
.stApp [data-testid="stCheckbox"] label:not(:has(input[role="switch"])) > div:first-of-type {{ background: #fff !important; border: 2px solid #b4beae !important; }}
.stApp [data-testid="stCheckbox"] label:not(:has(input[role="switch"])):has(input:checked) > div:first-of-type {{ background: {G800} !important; border-color: {G800} !important; }}
.stApp [data-testid="stCheckbox"] label > div:first-of-type svg polyline {{ stroke: #fff !important; }}
.stApp [data-testid="stCheckbox"] label:has(input[role="switch"]) > div:first-of-type {{ background: #c9d2c0 !important; }}
.stApp [data-testid="stCheckbox"] label:has(input[role="switch"]):has(input:checked) > div:first-of-type {{ background: {G800} !important; }}
.stApp [data-testid="stCheckbox"] label:has(input[role="switch"]) > div:first-of-type > div {{ background: #fff !important; }}
.stApp [data-testid="stMultiSelectTagsContainer"] [data-tag] {{ background: {TINT} !important; color: {G900} !important; }}
.stApp [data-testid="stMultiSelectTagsContainer"] [data-tag] * {{ color: {G900} !important; }}

/* 카드 제목, 숫자 띠 */
.fl-card-title {{ font-size: 1.3rem; font-weight: 800; color: {G900}; letter-spacing: -.4px; margin: .25rem 0 .35rem; }}
.fl-stats {{ display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); background: #fff; border: 1px solid {LINE}; border-radius: 14px; overflow: hidden; }}
.fl-stats > div {{ padding: .9rem 1.1rem; border-left: 1px solid {LINE}; }}
.fl-stats > div:first-child {{ border-left: 0; }}
.fl-stats .v {{ font-size: 1.7rem; font-weight: 800; color: {G900}; letter-spacing: -.5px; line-height: 1.2; }}
.fl-stats .v small {{ font-size: .95rem; font-weight: 600; color: {INK2}; margin-left: .15rem; }}
.fl-stats .k {{ font-size: .8rem; color: {INK2}; }}
.fl-source {{ font-size: .8rem; color: {INK2}; margin: .45rem .2rem 0; }}
.fl-rules {{ margin: .2rem 0 0; padding-left: 1.05rem; font-size: .88rem; line-height: 1.7; color: {INK}; }}
@media (max-width: 760px) {{ .fl-stats {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }} .fl-stats > div {{ border-left: 0; border-top: 1px solid {LINE}; }} }}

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
    """각 화면 맨 위 제목: 영문 소제목 + 큰 한글 제목."""
    st.markdown(f'<div class="fl-sec sm"><div class="eng">{esc(eyebrow.title())}</div><div class="ttl">{esc(title)}</div>'
                + (f'<div class="dsc">{desc}</div>' if desc else "") + "</div>", unsafe_allow_html=True)


def svg_url(svg: str) -> str:
    """SVG를 CSS 배경으로 쓸 수 있는 data: 주소로."""
    from urllib.parse import quote
    return "url(\"data:image/svg+xml," + quote(svg) + "\")"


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
