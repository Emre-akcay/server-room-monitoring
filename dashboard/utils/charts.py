"""
charts.py
----------
Yeniden kullanilabilir Plotly grafik yardimcilari. Tum sayfalarda tutarli
gorunum (renk, esik bantlari, tema) saglar.
"""
from __future__ import annotations
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px

from utils import config as C

TEMPLATE = "plotly_dark"


def _threshold_shapes(metric: str):
    """Esik bantlarini arka plan dikdortgenleri olarak dondurur."""
    th = C.THRESHOLDS.get(metric)
    shapes = []
    if not th:
        return shapes
    if th["critical_high"] is not None:
        shapes.append(dict(type="rect", xref="paper", x0=0, x1=1,
                           y0=th["critical_high"], y1=1e6,
                           fillcolor=C.COLORS["critical"], opacity=0.10,
                           line_width=0, layer="below"))
        shapes.append(dict(type="rect", xref="paper", x0=0, x1=1,
                           y0=th["warning_high"], y1=th["critical_high"],
                           fillcolor=C.COLORS["warning"], opacity=0.10,
                           line_width=0, layer="below"))
    if th["critical_low"] is not None:
        shapes.append(dict(type="rect", xref="paper", x0=0, x1=1,
                           y0=-1e6, y1=th["critical_low"],
                           fillcolor=C.COLORS["critical"], opacity=0.10,
                           line_width=0, layer="below"))
        shapes.append(dict(type="rect", xref="paper", x0=0, x1=1,
                           y0=th["critical_low"], y1=th["warning_low"],
                           fillcolor=C.COLORS["warning"], opacity=0.10,
                           line_width=0, layer="below"))
    return shapes


def timeseries(df, x, y, color=None, metric=None, title="", area=False):
    """Esik bantli zaman serisi cizgi/alan grafigi."""
    fn = px.area if area else px.line
    fig = fn(df, x=x, y=y, color=color, title=title, template=TEMPLATE)
    if metric:
        for s in _threshold_shapes(metric):
            fig.add_shape(**s)
        # Y eksenini esiklerin biraz uzerine sabitle
        th = C.THRESHOLDS[metric]
        ymax = df[y].max()
        if th["critical_high"]:
            ymax = max(ymax, th["critical_high"] * 1.05)
        fig.update_yaxes(range=[df[y].min() - 2, ymax])
    fig.update_layout(margin=dict(l=10, r=10, t=40, b=10), height=380,
                      legend_title_text="")
    return fig


def bar(df, x, y, title="", color=None):
    fig = px.bar(df, x=x, y=y, title=title, template=TEMPLATE, color=color)
    fig.update_layout(margin=dict(l=10, r=10, t=40, b=10), height=360)
    return fig


def heatmap(matrix, x_labels, y_labels, title="", colorscale="YlOrRd"):
    fig = go.Figure(data=go.Heatmap(z=matrix, x=x_labels, y=y_labels,
                                    colorscale=colorscale))
    fig.update_layout(template=TEMPLATE, title=title, height=420,
                      margin=dict(l=10, r=10, t=40, b=10))
    return fig


def gauge(value, title, vmax=100, metric=None, suffix="%"):
    """Esik renklerine sahip gosterge (gauge)."""
    steps, th = [], C.THRESHOLDS.get(metric) if metric else None
    if th and th["warning_high"] is not None:
        steps = [
            dict(range=[0, th["warning_high"]], color=C.COLORS["normal"]),
            dict(range=[th["warning_high"], th["critical_high"]],
                 color=C.COLORS["warning"]),
            dict(range=[th["critical_high"], vmax], color=C.COLORS["critical"]),
        ]
    fig = go.Figure(go.Indicator(
        mode="gauge+number", value=value,
        number={"suffix": f" {suffix}"},
        title={"text": title, "font": {"size": 14}},
        gauge={"axis": {"range": [0, vmax]},
               "bar": {"color": C.COLORS["accent"]},
               "steps": steps}))
    fig.update_layout(template=TEMPLATE, height=240,
                      margin=dict(l=20, r=20, t=50, b=10))
    return fig
