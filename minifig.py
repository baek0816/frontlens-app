"""plotly 파이썬 패키지가 없는 환경(브라우저 안에서 도는 Claude 페이지 버전)용 아주 작은 대용품.

app.py에서 쓰는 go.Figure 기능만 흉내 내서 plotly.js가 그대로 그릴 수 있는 JSON을 만든다.
plotly가 설치된 환경(로컬 실행, Streamlit Cloud)에서는 이 파일을 쓰지 않는다.
"""
from __future__ import annotations

import json

import numpy as np


def _clean(v):
    """numpy 값·배열을 JSON으로 바꿀 수 있는 형태로."""
    if isinstance(v, dict):
        return {k: _clean(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [_clean(x) for x in v]
    if isinstance(v, np.generic):
        v = v.item()
    elif isinstance(v, np.ndarray) or (hasattr(v, "tolist") and not isinstance(v, (str, bytes))):
        return [_clean(x) for x in v.tolist()]                        # 배열, pandas Series/Index
    if isinstance(v, float) and v != v:
        return None
    return v


def _merge(dst: dict, src: dict) -> dict:
    for k, v in src.items():
        if isinstance(v, dict) and isinstance(dst.get(k), dict):
            _merge(dst[k], v)
        else:
            dst[k] = v
    return dst


def _magic(kw: dict) -> dict:
    """plotly의 밑줄 표기(xaxis_title='x', title_font=...)를 중첩 dict로 바꾼다."""
    out: dict = {}
    for k, v in kw.items():
        parts = k.split("_")
        if len(parts) > 1 and parts[0] in ("xaxis", "yaxis", "title", "marker", "line", "polar", "legend"):
            d = out
            for p in parts[:-1]:
                d = d.setdefault(p, {})
            _merge(d, {parts[-1]: v}) if isinstance(v, dict) else d.__setitem__(parts[-1], v)
        else:
            _merge(out, {k: v}) if isinstance(v, dict) else out.__setitem__(k, v)
    # 제목 문자열은 {"text": ...}로
    for key in ("title",):
        if isinstance(out.get(key), str):
            out[key] = {"text": out[key]}
    for ax in ("xaxis", "yaxis"):
        if isinstance(out.get(ax), dict) and isinstance(out[ax].get("title"), str):
            out[ax]["title"] = {"text": out[ax]["title"]}
    return out


class _Attr(dict):
    """fig.layout.margin.l 처럼 점으로 읽기 (없으면 None)."""
    def __getattr__(self, k):
        v = self.get(k)
        return _Attr(v) if isinstance(v, dict) else v


def _trace(kind: str, **kw) -> dict:
    t = _magic(kw)
    t["type"] = kind
    return t


def Bar(**kw):
    return _trace("bar", **kw)


def Scatter(**kw):
    return _trace("scatter", **kw)


def Scatterpolar(**kw):
    return _trace("scatterpolar", **kw)


class Figure:
    def __init__(self, data=None):
        self.data = [data] if isinstance(data, dict) else list(data or [])
        self._layout: dict = {"shapes": [], "annotations": []}

    @property
    def layout(self):
        return _Attr(self._layout)

    def add_trace(self, t):
        self.data.append(t)
        return self

    def add_bar(self, **kw):
        return self.add_trace(Bar(**kw))

    def add_scatter(self, **kw):
        return self.add_trace(Scatter(**kw))

    def add_scatterpolar(self, **kw):
        return self.add_trace(Scatterpolar(**kw))

    def update_layout(self, **kw):
        _merge(self._layout, _magic(kw))
        return self

    def update_traces(self, **kw):
        upd = _magic(kw)
        for t in self.data:
            _merge(t, json.loads(json.dumps(upd)))
        return self

    def update_yaxes(self, **kw):
        _merge(self._layout.setdefault("yaxis", {}), kw)
        return self

    def _line(self, axis, value, line_dash=None, line_color=None, annotation_text=None, annotation_position=None):
        if axis == "y":
            shape = dict(type="line", xref="paper", x0=0, x1=1, yref="y", y0=value, y1=value)
        else:
            shape = dict(type="line", yref="paper", y0=0, y1=1, xref="x", x0=value, x1=value)
        shape["line"] = {"dash": line_dash or "solid", "color": line_color or "#666", "width": 1.5}
        self._layout["shapes"].append(shape)
        if annotation_text:
            pos = annotation_position or ""
            if axis == "y":
                ann = dict(xref="paper", x=1 if "right" in pos else 0, yref="y", y=value,
                           xanchor="right" if "right" in pos else "left",
                           yanchor="top" if "bottom" in pos else "bottom")
            else:
                ann = dict(yref="paper", y=1, xref="x", x=value, xanchor="left", yanchor="bottom")
            ann.update(text=annotation_text, showarrow=False, font={"size": 11, "color": "#5b6a61"})
            self._layout["annotations"].append(ann)
        return self

    def add_hline(self, y, **kw):
        return self._line("y", y, **kw)

    def add_vline(self, x, **kw):
        return self._line("x", x, **kw)

    def to_json(self) -> str:
        layout = dict(self._layout)
        layout.pop("template", None)
        return json.dumps({"data": _clean(self.data), "layout": _clean(layout)}, ensure_ascii=False)


HTML = """<div id="c" style="width:100%;height:{h}px"></div>
<script src="https://cdn.plot.ly/plotly-2.35.2.min.js"></script>
<script>{{
const f = {fig};
const L = Object.assign({{font: {{family: '"Noto Sans KR", system-ui, sans-serif', color: '#18241e'}},
  paper_bgcolor: 'rgba(0,0,0,0)', plot_bgcolor: '#ffffff', autosize: true}}, f.layout);
if (L.title && L.title.text) L.title = Object.assign({{x: 0, xanchor: 'left', font: {{size: 16, color: '#173e32'}}}}, L.title);
for (const ax of ['xaxis', 'yaxis']) L[ax] = Object.assign({{gridcolor: '#e3e6dd', zerolinecolor: '#dde2d5', automargin: true}}, L[ax] || {{}});
if (window.Plotly) Plotly.newPlot('c', f.data, L, {{displayModeBar: false, responsive: true}});
else document.getElementById('c').textContent = '그래프를 불러오지 못했습니다.';
}}</script>"""


def render(fig: Figure) -> None:
    import streamlit.components.v1 as components

    h = int(fig._layout.get("height") or 450)
    components.html(HTML.format(h=h, fig=fig.to_json().replace("</", "<\\/")), height=h + 8)
