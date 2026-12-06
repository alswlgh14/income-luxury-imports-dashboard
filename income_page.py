"""핵심 질문 페이지: 소득이 늘면 수입차(외제차) 등록도 늘까? (2000~2025년, 연간)

데이터: data/income_imports_annual.csv
- 1인당 실질 국민총소득(만 원, 2020년 기준년)과 전년 대비 증가율 · 국가지표체계(한국은행 국민계정)
- 수입 승용차 신규등록(대) · 국산 승용 내수(대) · KAIDA 시장점유율 표(회원사 수입 승용차)
"""
from pathlib import Path

import numpy as np
from scipy import stats
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

DATA = Path(__file__).resolve().parent / "data" / "income_imports_annual.csv"
FUEL = Path(__file__).resolve().parent / "data" / "imports_by_fuel.csv"
FUEL_COLORS = {"가솔린": "#6B7A90", "디젤": "#A9B4C2", "하이브리드(PHEV 포함)": "#E0B25B", "전기": "#C2418F"}
TESLA_SOURCE = ("테슬라 2020년(카이즈유) · 뉴데일리", "https://biz.newdaily.co.kr/site/data/html/2021/09/07/2021090700054.amp.html")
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


def load_fuel(gni):
    """수입 승용차 연료별 연간 등록(KAIDA). 테슬라는 2023년까지 협회 집계 밖이라 따로 더해요."""
    fuel = pd.read_csv(FUEL, encoding="utf-8-sig")
    fuel["하이브리드(PHEV 포함)"] = fuel["하이브리드"] + fuel["플러그인하이브리드"].fillna(0)
    fuel["내연기관"] = fuel["가솔린"] + fuel["디젤"]
    fuel["전기_테슬라포함"] = fuel["전기"] + fuel["테슬라_협회집계밖"].fillna(0)
    full = fuel[fuel["연도"] <= gni["연도"].max()].copy()
    full["전기증가율"] = 100 * full["전기_테슬라포함"].pct_change()
    full["내연증가율"] = 100 * full["내연기관"].pct_change()
    full = full.merge(gni[["연도", "GNI증가율"]], on="연도", how="left")
    return fuel, full


def fuel_lines(fuel, style):
    """③ 내연기관(가솔린+디젤) vs 전기차 등록 대수."""
    fig = go.Figure()
    fig.add_scatter(x=fuel["기간"], y=fuel["내연기관"], name="내연기관(가솔린+디젤)", mode="lines+markers+text",
                    line=dict(color="#6B7A90", width=3), marker=dict(size=8),
                    text=[f"{value / 1000:.0f}천" for value in fuel["내연기관"]], textposition="top center",
                    hovertemplate="%{x}<br>내연기관 %{y:,}대<extra></extra>")
    fig.add_scatter(x=fuel["기간"], y=fuel["전기_테슬라포함"], name="전기(테슬라 포함)", mode="lines+markers+text",
                    line=dict(color=FUEL_COLORS["전기"], width=3), marker=dict(size=8),
                    text=[f"{value / 1000:.0f}천" for value in fuel["전기_테슬라포함"]], textposition="bottom center",
                    hovertemplate="%{x}<br>전기(테슬라 포함) %{y:,}대<extra></extra>")
    fig.add_scatter(x=fuel["기간"], y=fuel["전기"], name="전기(KAIDA 집계만)", mode="lines",
                    line=dict(color=FUEL_COLORS["전기"], width=1.5, dash="dot"),
                    hovertemplate="%{x}<br>전기(KAIDA 집계) %{y:,}대<extra></extra>")
    fig.update_yaxes(title="수입 승용차 신규등록(대)", tickformat=",", rangemode="tozero")
    fig.update_xaxes(type="category")
    return style(fig, 400)


def fuel_share(fuel, style):
    """③ 연료별 비중(100% 누적). KAIDA 집계 기준."""
    fig = go.Figure()
    total = fuel[["가솔린", "디젤", "하이브리드(PHEV 포함)", "전기"]].sum(axis=1)
    for name in ["가솔린", "디젤", "하이브리드(PHEV 포함)", "전기"]:
        share = 100 * fuel[name] / total
        fig.add_bar(x=fuel["기간"], y=share, name=name, marker_color=FUEL_COLORS[name],
                    text=[f"{value:.0f}%" if value >= 4 else "" for value in share], textposition="inside",
                    customdata=fuel[name], hovertemplate="%{x}<br>" + name + " %{customdata:,}대 (%{y:.1f}%)<extra></extra>")
    fig.update_layout(barmode="stack", bargap=0.3, legend=dict(traceorder="normal"))
    fig.update_yaxes(title="연료별 비중(%)", ticksuffix="%", range=[0, 100])
    fig.update_xaxes(type="category")
    return style(fig, 380)


def ev_sorted_bars(full, style):
    """④ 소득 증가율이 낮은 해 → 높은 해 순으로 놓고, 그 해 전기차·내연기관 증가율을 막대로 보여 줌."""
    points = full.dropna(subset=["전기증가율", "GNI증가율"]).sort_values("GNI증가율")
    labels = [f"’{str(y)[2:]}<br>소득 {g:+.1f}%".replace("-", "−") for y, g in zip(points["연도"], points["GNI증가율"])]
    fig = go.Figure()
    fig.add_bar(x=labels, y=points["내연증가율"], name="내연기관(가솔린+디젤)", marker_color="#CBD3DD",
                text=[f"{v:+.0f}%".replace("-", "−") for v in points["내연증가율"]], textposition="outside",
                textfont=dict(color="#8A96A6"), customdata=points["연도"],
                hovertemplate="%{customdata}년<br>수입 내연기관 %{y:+.1f}%<extra></extra>")
    fig.add_bar(x=labels, y=points["전기증가율"], name="전기차(테슬라 포함)", marker_color=FUEL_COLORS["전기"],
                text=[f"{v:+.0f}%" for v in points["전기증가율"]], textposition="outside",
                customdata=points["연도"],
                hovertemplate="%{customdata}년<br>수입 전기차 %{y:+.1f}%<extra></extra>")
    fig.add_hline(y=0, line=dict(color="#A9B4C2", width=1))
    fig.add_annotation(xref="paper", yref="paper", x=1, y=1.1, showarrow=False, xanchor="right",
                       text="소득 증가율 낮음 → 높음", font=dict(size=12, color="#6B7A90"))
    fig.update_xaxes(title=None)
    low = min(points["내연증가율"].min(), points["전기증가율"].min())
    high = max(points["내연증가율"].max(), points["전기증가율"].max())
    fig.update_yaxes(title="수입 승용차 신규등록 전년 대비(%)", ticksuffix="%", zeroline=False,
                     range=[min(low, 0) - 15, high + 12])
    fig = style(fig, 440)
    fig.update_layout(barmode="group", bargap=0.3, bargroupgap=0.08, uniformtext_minsize=10)
    fig.update_traces(cliponaxis=False)
    return fig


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
    limit = ("<span class='limit'><b>데이터 한계</b> · 한 해 = 점 하나라 구간당 10–15개뿐 · 확산기 결과는 2002년에 크게 기댐 · "
             "상관이어도 소득이 원인이라는 뜻은 아님 · 1인당 평균 소득이라 구매층 소득과 다를 수 있음 · "
             "KAIDA 회원사만(병행수입 제외) · 2025년 소득 잠정치</span>")
    st.markdown(f"<div class='result'><strong>{headline}</strong><span>{detail}</span>{limit}</div>", unsafe_allow_html=True)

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

    def fit_text(sub):
        """단순 선형회귀(최소제곱) 요약: 기울기·R²·p값."""
        if len(sub) < 3:
            return "점이 3개 미만이라 계산 안 함"
        fit = stats.linregress(sub["GNI증가율"], sub["수입증감률"])
        verdict = "유의함" if fit.pvalue < 0.05 else "유의하지 않음"
        return (f"기울기 {fit.slope:+.1f} · R² {fit.rvalue ** 2:.2f} · p = {fit.pvalue:.3f} ({verdict})").replace("-", "−")

    def share(year):
        row = data.loc[data["연도"] == year, "수입점유율"]
        return f"{row.iloc[0]:.1f}%" if len(row) else "—"

    st.markdown(
        """<style>
.def-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: .7rem; margin: .4rem 0 .5rem; }
.def-card { background: #FFFFFF; border: 1px solid #DCE3EC; border-radius: 10px; padding: .7rem .9rem; word-break: keep-all; }
.def-card b { display: block; color: #1B2A41; font-size: .95rem; margin-bottom: .25rem; }
.def-card span { color: #5B6B82; font-size: .86rem; line-height: 1.55; }
@media (max-width: 900px) { .def-grid { grid-template-columns: 1fr; } }
</style>""" + f"""<div class='def-grid'>
<div class='def-card'><b>확산기 {data['연도'].min() + 1}–{SPLIT - 1}년</b>
<span>수입차가 퍼져 나가던 시기<br>수입차 비중 {share(2000)} → {share(SPLIT - 1)}</span></div>
<div class='def-card'><b>성숙기 {SPLIT}–{data['연도'].max()}년</b>
<span>수입차 시장이 자리 잡은 시기<br>수입차 비중 {share(SPLIT)}–{share(data['연도'].max())} 유지 · 비중 15%를 넘은 다음 해부터</span></div>
<div class='def-card'><b>상관계수 r · 점선(단순 선형회귀)</b>
<span>확산기({len(early)}개 해): {fit_text(early)}<br>
성숙기({len(late)}개 해): {fit_text(late)}<br>
기울기 = 소득 증가율 1%p 차이당 등록 증감률 차이(%p) · p &lt; 0.05면 유의</span></div>
</div>""", unsafe_allow_html=True)
    h["footnote"](f"한 해 = 점 하나라 관측치가 적음(구간당 {min(len(early), len(late))}~{max(len(early), len(late))}개) · "
                  "상관이 있어도 소득이 원인이라는 뜻은 아님 · 확산기 결과는 2002년(소득 +8.1%, 등록 +108%)에 크게 기댐 "
                  "(빼면 기울기 +3.7, p = 0.16) · 전체 기간에서 경계를 2011년으로 옮겨도 뒤 구간 r = +0.14로 결론 같음")

    h["section"]("② 장기 추이", f"{start}–{end}년 · 막대 = 수입 승용차 등록(색은 구간), 선 = 1인당 실질 GNI(오른쪽 축)")
    h["show"](long_run(data, start, end, h["style"]), "inc_long")
    h["footnote"]("두 값 모두 오른쪽으로 갈수록 커져서, 수준끼리 비교하면 관계가 실제보다 강해 보여요. 그래서 ①은 증가율끼리 비교해요.")

    fuel, full = load_fuel(data)
    first_f, last_f = fuel.iloc[0], fuel.iloc[-1]
    h["section"]("③ 내연기관 대비 전기차 (수입 승용차)",
                 f"{first_f['기간']}–{last_f['기간']} · KAIDA 연료별 · 2023년까지 협회 밖이던 테슬라를 더한 선(실선)과 협회 집계만(점선)")
    h["show"](fuel_lines(fuel, h["style"]), "inc_fuel_lines")
    h["show"](fuel_share(fuel, h["style"]), "inc_fuel_share")
    h["footnote"](f"내연기관(가솔린+디젤)은 {first_f['내연기관']:,}대 → {last_f['내연기관']:,}대, "
                  f"전기(테슬라 포함)는 {first_f['전기_테슬라포함']:,}대 → {last_f['전기_테슬라포함']:,}대. "
                  "KAIDA ‘하이브리드’에는 마일드 하이브리드(엔진 중심)가 들어 있어, 가솔린·디젤 감소의 일부는 "
                  "분류가 하이브리드로 옮겨 간 영향이에요(2025년 마일드 하이브리드 13만 6,839대). 2025년부터 PHEV는 하이브리드에 합쳐 발표돼요. "
                  "비중 막대는 KAIDA 집계만이라 2023년까지 테슬라가 빠져 있어요.")

    points_ev = full.dropna(subset=["전기증가율", "GNI증가율"])
    r_ev = points_ev["GNI증가율"].corr(points_ev["전기증가율"])
    h["section"]("④ 소득과 전기차 등록",
                 f"{points_ev['연도'].min()}–{points_ev['연도'].max()}년 · 왼쪽부터 소득 증가율이 낮은 해 순 · 소득과 관계가 있다면 오른쪽으로 갈수록 막대가 높아져야 함 · 전기차는 테슬라 포함")
    st.markdown(
        f"<div class='result'><strong>소득 증가율과 수입 전기차 증가율의 상관계수는 r = {r_ev:+.2f}로, 관계가 보이지 않아요."
        .replace("-", "−") +
        "</strong><span>소득이 줄어든 2022년(−0.3%)에도 전기차는 56% 늘었고, 소득 증가가 가장 컸던 2024년(+4.3%)엔 15%로 "
        "오히려 작게 늘었어요(가장 작았던 해는 2023년 14%). 점이 5개뿐이라 통계적으로 판단하기엔 이르고, 전기차는 신차·가격 인하·보조금 같은 "
        "전기차만의 사정에 더 크게 움직여요.</span>"
        "<span class='limit'><b>데이터 한계</b> · 점 5개라 통계 판단 불가 · 테슬라 2021–2023년은 보도 수치로 보완 · "
        "가격·보조금·신차 변수 미반영</span></div>", unsafe_allow_html=True)
    h["show"](ev_sorted_bars(full, h["style"]), "inc_ev_bars")
    h["footnote"]("연간 소득은 해마다 값이 하나라 비교할 수 있는 해가 적어요. 지역별 소득과 지역별 전기차 등록을 비교하면 "
                  "관측치를 늘릴 수 있어요.")

    h["section"]("읽을 때 주의할 점")
    st.markdown(
        "- **같이 오른다고 원인은 아니에요.** 2000년대 수입차 증가는 소득뿐 아니라 수입차가 처음 퍼지는 과정(점유율 0.4% → 15%)이 컸어요.\n"
        f"- **{SPLIT}년 이후**에는 소득이 늘어도 수입차 등록이 줄어든 해가 여러 번 있어요(2016·2019·2023·2024년). "
        "브랜드 공급, 신차, 가격·금리, 법인 구매 같은 다른 요인을 함께 봐야 해요.\n"
        "- 수입차 등록은 KAIDA 회원사 승용차만이라 병행수입·비회원사(예: 협회 표에 없는 2023년 이전 테슬라)가 빠져요.\n"
        "- 2025년 소득은 잠정치예요.")

    h["section"]("출처")
    fuel_sources = dict(zip(fuel["출처"], fuel["출처_URL"]))
    links = SOURCES + [(f"수입 승용차 연료별 · {label}", url) for label, url in fuel_sources.items()] + [TESLA_SOURCE,
        ("테슬라 2021년(KAIDA·카이즈유) · 아주경제", "https://www.ajunews.com/view/20220119155528898"),
        ("테슬라 2022년(협회 미집계 14,571대) · Korea JoongAng Daily", "https://v.daum.net/v/fIJ5bZdYPJ"),
        ("테슬라 2023년(카이즈유) · 시사저널e", "https://www.sisajournal-e.com/news/articleView.html?idxno=424425"),
        ("2025년 마일드 하이브리드 · 스타뉴스(KAIDA)", "https://www.starnewskorea.com/business-life/2026/03/26/2026032609463468472")]
    st.markdown("\n".join(f"- [{label}]({url})" for label, url in links))
    with st.expander("연도별 데이터"):
        view = data.copy()
        view["수입증감률"] = view["수입증감률"].round(1)
        view["수입점유율"] = view["수입점유율"].round(2)
        st.dataframe(view, hide_index=True, width="stretch")
