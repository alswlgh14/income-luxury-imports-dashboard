"""핵심 질문 페이지: 소득이 늘면 수입차(외제차) 등록도 늘까? (2000~2025년, 연간)

데이터: data/income_imports_annual.csv
- 1인당 실질 국민총소득(만 원, 2020년 기준년)과 전년 대비 증가율 · 국가지표체계(한국은행 국민계정)
- 수입 승용차 신규등록(대) · 국산 승용 내수(대) · KAIDA 시장점유율 표(회원사 수입 승용차)
"""
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

DATA = Path(__file__).resolve().parent / "data" / "income_imports_annual.csv"
EARLY, LATE = "확산기", "성숙기"
SPLIT = 2016  # 수입차 점유율이 15%대에 올라선 뒤(2015년 15.5%)부터를 성숙기로 봐요
PERIOD_COLORS = {EARLY: "#9DB7DC", LATE: "#0F8A7E"}
GNI_COLOR, IMPORT_COLOR = "#1B2A41", "#0F8A7E"
SOURCES = [
    ("1인당 실질 국민총소득 · 국가지표체계(한국은행 국민계정, 2020년 기준년)",
     "https://www.index.go.kr/unity/potal/eNara/sub/showStblGams3.do?stts_cd=422101&idx_cd=4221&freq=Y&period=2000:2025"),
    ("수입 승용차 신규등록·국산 내수 · KAIDA 시장점유율 표", "https://www.kaida.co.kr/ko/statistics/kaidaShareList.do"),
]


def load():
    data = pd.read_csv(DATA, encoding="utf-8-sig")
    data["수입증감률"] = 100 * data["수입승용차_등록"].pct_change()
    data["수입점유율"] = 100 * data["수입승용차_등록"] / (data["수입승용차_등록"] + data["국산_내수"])
    data["구간"] = np.where(data["연도"] >= SPLIT, LATE, EARLY)
    return data


def corr_text(frame):
    if len(frame) < 3:
        return "—"
    return f"{frame['GNI증가율'].corr(frame['수입증감률']):+.2f}".replace("-", "−")


def scatter(points, style):
    """소득 증가율(가로) vs 수입차 등록 증감률(세로). 구간별 색과 추세선."""
    fig = go.Figure()
    for period in [EARLY, LATE]:
        sub = points[points["구간"] == period]
        if sub.empty:
            continue
        label = f"{period} {sub['연도'].min()}–{sub['연도'].max()} (r = {corr_text(sub)})"
        fig.add_scatter(x=sub["GNI증가율"], y=sub["수입증감률"], mode="markers+text", name=label,
                        text=[f"’{str(year)[2:]}" for year in sub["연도"]], textposition="top center",
                        textfont=dict(size=11, color="#4A5568"),
                        marker=dict(size=11, color=PERIOD_COLORS[period], line=dict(color="#FFFFFF", width=1)),
                        customdata=sub["연도"],
                        hovertemplate="%{customdata}년<br>소득 %{x:+.1f}%<br>수입차 등록 %{y:+.1f}%<extra></extra>")
        if len(sub) >= 3:
            slope, intercept = np.polyfit(sub["GNI증가율"], sub["수입증감률"], 1)
            xs = np.array([sub["GNI증가율"].min(), sub["GNI증가율"].max()])
            fig.add_scatter(x=xs, y=slope * xs + intercept, mode="lines", showlegend=False, hoverinfo="skip",
                            line=dict(color=PERIOD_COLORS[period], width=2, dash="dot"))
    fig.add_hline(y=0, line=dict(color="#A9B4C2", width=1))
    fig.add_vline(x=0, line=dict(color="#A9B4C2", width=1))
    fig.update_xaxes(title="1인당 실질 국민총소득 전년 대비 증가율(%)", ticksuffix="%", zeroline=False)
    fig.update_yaxes(title="수입 승용차 신규등록 전년 대비(%)", ticksuffix="%", zeroline=False)
    return style(fig, 520)


def long_run(data, start, end, style):
    """수입 승용차 등록(막대)과 1인당 실질 GNI(선) · 점유율은 툴팁."""
    rows = data[data["연도"].between(start, end)]
    fig = go.Figure()
    fig.add_bar(x=rows["연도"], y=rows["수입승용차_등록"], name="수입 승용차 신규등록(대)",
                marker_color=[PERIOD_COLORS[period] for period in rows["구간"]], customdata=rows["수입점유율"],
                hovertemplate="%{x}년<br>수입 승용차 %{y:,}대<br>승용 내수 중 %{customdata:.1f}%<extra></extra>")
    fig.add_scatter(x=rows["연도"], y=rows["실질GNI_만원"], name="1인당 실질 GNI(만 원)", yaxis="y2",
                    mode="lines+markers", line=dict(color=GNI_COLOR, width=3), marker=dict(size=6),
                    hovertemplate="%{x}년<br>1인당 실질 GNI %{y:,}만 원<extra></extra>")
    fig.update_layout(yaxis=dict(title="수입 승용차 신규등록(대)", tickformat=","),
                      yaxis2=dict(title="1인당 실질 GNI(만 원)", overlaying="y", side="right", tickformat=",",
                                  showgrid=False, rangemode="tozero"),
                      bargap=0.25)
    fig.update_xaxes(dtick=2)
    fig = style(fig, 420)
    fig.update_layout(margin=dict(r=70))
    return fig


def render(h):
    data = load()
    years = data["연도"].tolist()
    with st.sidebar:
        st.header("필터")
        st.caption("이 페이지에만 적용돼요. 전년 대비 비교라 첫해의 다음 해부터 점이 찍혀요.")
        start, end = st.select_slider("기간 (연도)", options=years, value=(years[0], years[-1]),
                                      format_func=lambda year: f"{year}년", key="inc_period")
    points = data[data["연도"].between(start + 1, end)].dropna(subset=["수입증감률"])

    st.title("소득이 늘면 수입차도 늘까?")
    st.markdown("<p class='subtitle'>1인당 실질 국민총소득과 수입 승용차 신규등록 · 연간</p>", unsafe_allow_html=True)
    st.markdown(f"<div class='filter-line'><span class='filter-chip'>{start}–{end}년 · 전년 대비 {len(points)}개 해</span>"
                "<span class='filter-hint'>왼쪽 위 » 버튼에서 기간 변경</span></div>", unsafe_allow_html=True)
    if len(points) < 3:
        st.info("전년 대비 점이 3개 이상 되도록 기간을 넓혀 주세요.")
        return

    # 결론 문장: 고른 기간에서 바로 계산
    up = points[points["GNI증가율"] > 0]
    both = up[up["수입증감률"] > 0]
    early, late = points[points["구간"] == EARLY], points[points["구간"] == LATE]
    headline = f"소득이 늘어난 {len(up)}개 해 중 {len(both)}개 해에 수입차 등록도 늘었어요."
    parts = []
    for name, sub in [(EARLY, early), (LATE, late)]:
        if len(sub) >= 3:
            sub_up = sub[sub["GNI증가율"] > 0]
            parts.append(f"{name}({sub['연도'].min()}–{sub['연도'].max()}) 상관계수 r = {corr_text(sub)}, "
                         f"소득 증가 {len(sub_up)}개 해 중 {int((sub_up['수입증감률'] > 0).sum())}개 해 함께 증가")
    detail = " · ".join(parts) + ("." if parts else "")
    if len(early) >= 3 and len(late) >= 3:
        detail += (" 수입차가 퍼지던 시기에는 소득과 함께 움직였지만, 점유율이 15%를 넘은 뒤로는 "
                   "소득 증가율로 설명되지 않아요.")
    st.markdown(f"<div class='result'><strong>{headline}</strong><span>{detail}</span></div>", unsafe_allow_html=True)

    first, last = data[data["연도"] == start].iloc[0], data[data["연도"] == end].iloc[0]
    slot, pct = h["slot_number"], h["pct"]

    def card(label, scope, value, unit, before, after, points_change=False):
        if points_change:  # 비중은 %p로
            change_text = f"{after - before:+.1f}%p".replace("-", "−")
            rising = after >= before
        elif after / before >= 5:  # 몇십 배로 늘면 배수로
            change_text, rising = f"{after / before:.0f}배", True
        else:
            change_text = pct(100 * (after / before - 1))
            rising = after >= before
        direction, arrow = ("up", "▲") if rising else ("down", "▼")
        return (f"<div class='kpi'><div class='kpi-label'>{label}</div><div class='kpi-scope'>{scope}</div>"
                f"<div class='kpi-value'>{slot(value)}<small>{unit}</small></div>"
                f"<div class='kpi-delta'><b class='{direction}'>{arrow} {slot(change_text)}</b> · {start}년 대비</div></div>")

    cards = [
        card("1인당 실질 GNI", f"{end}년", f"{last['실질GNI_만원']:,}", "만 원", first["실질GNI_만원"], last["실질GNI_만원"]),
        card("수입 승용차 신규등록", f"{end}년 · KAIDA 회원사", f"{last['수입승용차_등록']:,}", "대",
             first["수입승용차_등록"], last["수입승용차_등록"]),
        card("승용 내수 중 수입차 비중", f"{end}년", f"{last['수입점유율']:.1f}", "%", first["수입점유율"], last["수입점유율"],
             points_change=True),
    ]
    st.markdown(f"<div class='kpi-grid'>{''.join(cards)}</div>", unsafe_allow_html=True)

    h["section"]("① 소득 증가율과 수입차 등록 증감률",
                 f"점 하나 = 한 해({points['연도'].min()}–{points['연도'].max()}) · 오른쪽 위일수록 둘 다 늘어난 해 · 점선은 구간별 추세")
    h["show"](scatter(points, h["style"]), "inc_scatter")
    h["footnote"](f"r은 두 증가율의 피어슨 상관계수예요. 해마다 점이 하나라 관측치가 적고(구간당 10~15개), "
                  "상관이 있어도 소득이 원인이라는 뜻은 아니에요.")

    h["section"]("② 장기 추이", f"{start}–{end}년 · 막대 = 수입 승용차 등록(색은 구간), 선 = 1인당 실질 GNI(오른쪽 축)")
    h["show"](long_run(data, start, end, h["style"]), "inc_long")
    h["footnote"]("두 값 모두 오른쪽으로 갈수록 커져서, 수준끼리 비교하면 관계가 실제보다 강해 보여요. 그래서 ①은 증가율끼리 비교해요.")

    h["section"]("읽을 때 주의할 점")
    st.markdown(
        "- **같이 오른다고 원인은 아니에요.** 2000년대 수입차 증가는 소득뿐 아니라 수입차가 처음 퍼지는 과정(점유율 0.4% → 15%)이 컸어요.\n"
        f"- **{SPLIT}년 이후**에는 소득이 늘어도 수입차 등록이 줄어든 해가 여러 번 있어요(2016·2019·2023·2024년). "
        "브랜드 공급, 신차, 가격·금리, 법인 구매 같은 다른 요인을 함께 봐야 해요.\n"
        "- 수입차 등록은 KAIDA 회원사 승용차만이라 병행수입·비회원사(예: 협회 표에 없는 2023년 이전 테슬라)가 빠져요.\n"
        "- 2025년 소득은 잠정치예요.")

    h["section"]("출처")
    st.markdown("\n".join(f"- [{label}]({url})" for label, url in SOURCES))
    with st.expander("연도별 데이터"):
        view = data.copy()
        view["수입증감률"] = view["수입증감률"].round(1)
        view["수입점유율"] = view["수입점유율"].round(2)
        st.dataframe(view, hide_index=True, width="stretch")
