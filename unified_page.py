"""통합 대시보드: 소득이 늘어난 해, 수입차 등록도 늘었을까?

한 페이지에서 세 질문을 차례로 따라가요.
  1. 시장 전체와 고급 브랜드는 소득과 함께 움직였나?   (KAIDA 수입 승용차 전체 · 고급 브랜드 공통 13개)
  2. 고급 수입차 안에서는 어떤 브랜드가 달랐나?        (KAIDA 브랜드별 연간 신규등록)
  3. 수입 전기차에서는 테슬라와 기존 브랜드가 어떻게 달랐나? (DataFact 확인된 BEV 모델별 신규등록)

집계 원칙
- 고급 브랜드는 '브랜드' 분류, BEV는 '동력원' 분류라 겹쳐요(BMW 전기차는 둘 다). 둘을 더하거나 점유율로 나누지 않아요.
- KAIDA 수입 승용차 전체는 2023년까지 테슬라가 빠져 있어요. 공식 합계를 그대로 쓰고 2024년에 범위 변경을 표시해요.
- 결측(미출시 · 자료 없음 · 비공개)은 0으로 바꾸지 않아요.
"""
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components
from scipy import stats

import income_page

ROOT = Path(__file__).resolve().parent
EV_CSV = ROOT / "data" / "ev_registrations.csv"

# 색의 의미는 페이지 전체에서 하나로 맞춰요.
C_GNI = "#192638"      # 소득
C_IMPORT = "#8E9BAE"   # 수입 승용차 전체(KAIDA)
C_LUX = "#0F8A7E"      # 고급 브랜드
C_EV = "#C2418F"       # 전기차(BEV) · 전기차 전용 브랜드
C_EV_LIGHT = "#E9B3D2"
C_MUTED = "#5B6B80"
C_FLAG = "#B4392F"

EV_ONLY = "전기차 전용 브랜드(테슬라·폴스타·BYD)"
EV_LAUNCH = {"BYD": "2025-01", "지커": "2026-01"}  # 국내 출시 전 달은 '미출시'
BRIDGE_BRAND = "BMW"


# ── 데이터 ────────────────────────────────────────────────────────────────
def annual_frame(counts, lux13):
    """연도별 세 지표(소득 · 수입 승용차 전체 · 고급 13개)와 전년 대비 증감률."""
    inc = income_page.load().set_index("연도")
    frame = pd.DataFrame({
        "GNI": inc["실질GNI_만원"], "GNI증가율": inc["GNI증가율"], "수입": inc["수입승용차_등록"],
    })
    frame["수입증감률"] = 100 * frame["수입"].pct_change()
    lux = counts[lux13].sum(axis=1).astype(float)
    frame["고급"] = lux.reindex(frame.index)          # 2021–2025만 값, 나머지는 NaN
    frame["고급증감률"] = 100 * frame["고급"] / frame["고급"].shift(1) - 100
    return frame


@st.cache_data
def load_ev():
    data = pd.read_csv(EV_CSV, encoding="utf-8-sig")
    model = data[data["기간_단위"] == "월(모델)"].copy()
    model["월"] = model["기간_시작"]
    model["연"] = model["월"].str[:4].astype(int)
    model["월번호"] = model["월"].str[5:7].astype(int)
    model["비공개"] = model["상태"].str.startswith("비공개")
    kaida = data[data["기간_단위"] == "월"].copy()
    return model, kaida


def ev_status(brand, year_months, rows):
    """브랜드·기간의 값과 상태. 행이 없으면 출시 전이면 '미출시', 아니면 '표에 없음'."""
    if rows.empty:
        launch = EV_LAUNCH.get(brand)
        if launch and max(year_months) < launch:
            return np.nan, "미출시", 0
        return np.nan, "표에 없음", 0
    value = rows["신규등록_대수"].sum(min_count=1)
    hidden = int(rows["비공개"].sum())
    if pd.isna(value):
        return np.nan, "비공개(5대 미만)", hidden
    return float(value), "확인", hidden


def ev_brand_table(model, periods):
    """periods: {라벨: [월, ...]} → 브랜드별 BEV 합계와 상태."""
    rows = []
    for brand in model["브랜드"].unique():
        for label, months in periods.items():
            part = model[(model["브랜드"] == brand) & (model["월"].isin(months))]
            value, status, hidden = ev_status(brand, months, part)
            rows.append({"브랜드": brand, "기간": label, "대수": value, "상태": status, "비공개칸": hidden,
                         "그룹": part["비교_그룹"].iloc[0] if not part.empty else
                         model.loc[model["브랜드"] == brand, "비교_그룹"].iloc[0]})
    return pd.DataFrame(rows)


def ev_model_table(model, brand, periods):
    rows = []
    sub = model[model["브랜드"] == brand]
    for name in sub["모델"].unique():
        for label, months in periods.items():
            part = sub[(sub["모델"] == name) & (sub["월"].isin(months))]
            value, status, hidden = ev_status(brand, months, part)
            rows.append({"모델": name, "기간": label, "대수": value, "상태": status, "비공개칸": hidden})
    return pd.DataFrame(rows)


def months_of(year, last=12):
    return [f"{year}-{m:02d}" for m in range(1, last + 1)]


def fmt_count(value, status):
    return f"{value:,.0f}대" if status == "확인" else status


# ── 차트 ──────────────────────────────────────────────────────────────────
def yoy_bars(frame, years, style, pct):
    """세 지표의 전년 대비 증감률을 같은 %축·0% 기준선에서 연도별로 나란히."""
    fig = go.Figure()
    labels = [f"{y}년" for y in years]
    series = [("1인당 실질 GNI", "GNI증가율", C_GNI), ("수입 승용차 전체(KAIDA)", "수입증감률", C_IMPORT),
              ("고급 브랜드 공통 13개", "고급증감률", C_LUX)]
    for name, col, color in series:
        values = frame.loc[years, col]
        fig.add_bar(x=labels, y=values, name=name, marker_color=color,
                    text=[pct(v) if pd.notna(v) else "" for v in values], textposition="outside",
                    textfont=dict(size=12, color=color if color != C_IMPORT else "#5F6E82"), cliponaxis=False,
                    hovertemplate="%{x} " + name + " %{y:+.1f}%<extra></extra>")
    lo = np.nanmin(frame.loc[years, ["GNI증가율", "수입증감률", "고급증감률"]].to_numpy())
    hi = np.nanmax(frame.loc[years, ["GNI증가율", "수입증감률", "고급증감률"]].to_numpy())
    top = max(hi, 0) + 7
    for year in years:
        row = frame.loc[year]
        if pd.isna(row["고급증감률"]):
            fig.add_annotation(x=f"{year}년", y=0.6, text="고급 13개<br>2020년<br>자료 없음", showarrow=False,
                               xshift=62, font=dict(size=10, color=C_MUTED), yanchor="bottom")
        regs = [row["수입증감률"], row["고급증감률"]]
        if pd.notna(row["GNI증가율"]) and all(pd.notna(v) for v in regs):
            if all(np.sign(v) != np.sign(row["GNI증가율"]) for v in regs):
                arrow = "소득↑ 등록↓" if row["GNI증가율"] > 0 else "소득↓ 등록↑"
                fig.add_annotation(x=f"{year}년", y=top, text=f"<b>엇갈림</b> {arrow}", showarrow=False,
                                   font=dict(size=11, color=C_FLAG), yanchor="bottom")
        if year == 2024:
            fig.add_annotation(x=f"{year}년", y=min(lo, 0) - 4, text="수입 전체: 2024년부터 테슬라 포함<br>(집계 범위 변경)",
                               showarrow=False, font=dict(size=10, color=C_MUTED), yanchor="top")
    fig.add_hline(y=0, line=dict(color="#7D8899", width=1.2))
    fig.update_yaxes(title="전년 대비(%)", ticksuffix="%", zeroline=False, range=[min(lo, 0) - 14, top + 6])
    fig.update_xaxes(title=None, type="category")
    fig = style(fig, 430)
    fig.update_layout(barmode="group", bargap=0.28, bargroupgap=0.06)
    return fig


def long_run_chart(frame, style):
    data = frame.loc[2000:2025]
    fig = go.Figure()
    fig.add_bar(x=data.index, y=data["수입"], name="수입 승용차 신규등록(대, 왼쪽)", marker_color=C_IMPORT,
                hovertemplate="%{x}년 %{y:,}대<extra></extra>")
    fig.add_scatter(x=data.index, y=data["GNI"], name="1인당 실질 GNI(만 원, 오른쪽)", yaxis="y2",
                    mode="lines+markers", line=dict(color=C_GNI, width=2.4), marker=dict(size=5),
                    hovertemplate="%{x}년 %{y:,}만 원<extra></extra>")
    fig.add_vline(x=2023.5, line=dict(color=C_MUTED, width=1, dash="dot"))
    fig.add_annotation(x=2023.5, y=1, yref="paper", text="2024년~ 테슬라 포함", showarrow=False,
                       xanchor="right", font=dict(size=10, color=C_MUTED))
    fig = style(fig, 380)
    fig.update_layout(yaxis=dict(title="대", tickformat=","),
                      yaxis2=dict(title="만 원", overlaying="y", side="right", showgrid=False, tickformat=",",
                                  rangemode="tozero"))
    return fig


def long_scatter(frame, style):
    data = frame.loc[2001:2025].dropna(subset=["수입증감률"])
    fig = go.Figure()
    for name, part, color in [("2001–2015 (수입차가 퍼지던 시기)", data.loc[:2015], "#B7C1CE"),
                              ("2016–2025 (비중 15% 이후)", data.loc[2016:], C_IMPORT)]:
        fit = stats.linregress(part["GNI증가율"], part["수입증감률"])
        fig.add_scatter(x=part["GNI증가율"], y=part["수입증감률"], mode="markers+text", name=f"{name} r = {fit.rvalue:+.2f}".replace("-", "−"),
                        text=[f"’{str(y)[2:]}" for y in part.index], textposition="top center",
                        textfont=dict(size=10, color=C_MUTED),
                        marker=dict(size=9, color=color, line=dict(color="#5F6E82", width=0.6)),
                        hovertemplate="%{text}년 소득 %{x:+.1f}% · 수입 승용차 %{y:+.1f}%<extra></extra>")
        xs = np.linspace(part["GNI증가율"].min(), part["GNI증가율"].max(), 20)
        fig.add_scatter(x=xs, y=fit.intercept + fit.slope * xs, mode="lines", showlegend=False, hoverinfo="skip",
                        line=dict(color=color if color != "#B7C1CE" else "#9AA7B8", dash="dot", width=1.6))
    fig.add_hline(y=0, line=dict(color="#A9B4C2", width=1))
    fig.add_vline(x=0, line=dict(color="#A9B4C2", width=1))
    fig.update_xaxes(title="1인당 실질 GNI 전년 대비(%)", ticksuffix="%", zeroline=False)
    fig.update_yaxes(title="수입 승용차 등록 전년 대비(%)", ticksuffix="%", zeroline=False)
    return style(fig, 380)


def rank_chart(table, style, title_color):
    """가로 막대 순위: 큰 브랜드가 맨 위, 막대 끝에 실제 대수."""
    table = table.sort_values("대수", ascending=True)
    fig = go.Figure()
    fig.add_bar(y=table["브랜드"], x=table["대수"], orientation="h",
                marker_color=[C_EV if g == "전기차" else C_LUX for g in table["세그먼트"]],
                text=[f"{v:,.0f}대" for v in table["대수"]], textposition="outside", cliponaxis=False,
                customdata=table[["세그먼트", "전년대비"]].to_numpy(),
                hovertemplate="%{y} %{x:,}대<br>%{customdata[0]} · 전년 대비 %{customdata[1]}<extra></extra>")
    fig.update_xaxes(title="신규등록(대)", tickformat=",", range=[0, table["대수"].max() * 1.17])
    fig.update_yaxes(title=None)
    return style(fig, max(260, 34 * len(table) + 60), legend=False)


def paired_bars(table, key_col, periods, style, colors, height_per=46, unit_note=""):
    """두 기간을 나란히 놓은 가로 막대. 값이 없으면 막대 대신 상태 글자를 적어요."""
    order = (table[table["기간"] == periods[-1]].assign(v=lambda d: d["대수"].fillna(-1))
             .sort_values("v", ascending=True)[key_col].tolist())
    fig = go.Figure()
    for label, color in zip(periods, colors):
        part = table[table["기간"] == label].set_index(key_col).reindex(order)
        texts = [f"{v:,.0f}대" if s == "확인" else s
                 for v, s, h in zip(part["대수"], part["상태"], part["비공개칸"])]
        fig.add_bar(y=order, x=part["대수"].fillna(0), name=label, orientation="h", marker_color=color,
                    text=texts, textposition="outside", cliponaxis=False,
                    textfont=dict(size=11, color=INK_SOFT),
                    customdata=[f"5대 미만이라 가려진 칸 {h}개는 합계에서 뺌(실제는 {h}–{4 * h}대 더 많음)" if h else s
                                for s, h in zip(part["상태"], part["비공개칸"])],
                    hovertemplate="%{y} · " + label + " %{x:,}대<br>%{customdata}<extra></extra>")
    top = table["대수"].max()
    fig.update_xaxes(title=f"BEV 신규등록(대){unit_note}", tickformat=",", range=[0, (top if pd.notna(top) else 1) * 1.28])
    fig.update_yaxes(title=None)
    fig = style(fig, max(240, height_per * len(order) + 70))
    fig.update_layout(barmode="group", bargap=0.25, bargroupgap=0.05,
                      legend=dict(traceorder="reversed"))
    return fig


INK_SOFT = "#33435A"


# ── 화면 ──────────────────────────────────────────────────────────────────
EXPLAIN_CSS = """<style>
.result { padding: 1rem 1.25rem !important; }
.result strong { font-size: 1.45rem !important; line-height: 1.45; }
.result span { font-size: 1.05rem !important; line-height: 1.65; margin-top: .4rem !important; color: #33435A !important; }
.result .limit { font-size: 1rem !important; margin-top: .7rem !important; padding-top: .6rem !important; }
.chart-head { margin: .3rem 0 .55rem; color: #192638; word-break: keep-all; }
.chart-head strong { display: block; font-size: 1.02rem; margin-bottom: .2rem; }
.chart-head p { margin: .1rem 0; font-size: .93rem; line-height: 1.6; display: flex; gap: .5rem; }
.chart-head p b { flex: 0 0 5.4em; color: #192638; }
</style>"""


def explain(title, shows, means):
    """플롯 위에 제목과 '보여주는 것 / 의미' 두 줄만 적는다."""
    st.markdown(f"<div class='chart-head'><strong>{title}</strong><p><b>보여주는 것</b>{shows}</p>"
                f"<p><b>의미</b>{means}</p></div>", unsafe_allow_html=True)


def josa(word, with_final, without_final):
    """받침이 있으면 with_final(이·은), 없으면 without_final(가·는). 한글이 아니면 받침 없음으로 본다."""
    last = word.rstrip(")").split("(")[0][-1]
    if "가" <= last <= "힣":
        return word + (with_final if (ord(last) - 0xAC00) % 28 else without_final)
    return word + without_final


def month_label(m):
    return f"{m[:4]}년 {int(m[5:])}월"


def change(a, b):
    return f"{100 * b / a - 100:+.0f}%".replace("-", "−")


def render(h, focus=None):
    style, show, pct = h["style"], h["show"], h["pct"]
    counts, groups, lux13, launch = h["counts"], h["groups"], h["lux13"], h["launch"]
    luxury_groups = h["luxury_groups"]
    frame = annual_frame(counts, lux13)
    model, kaida = load_ev()
    st.html(EXPLAIN_CSS)

    # 사이드바: 시장 비교 기간과 바로가기만.
    with st.sidebar:
        st.markdown("#### 시장 비교 기간")
        start, end = st.select_slider("시장 비교 기간", options=list(range(2021, 2026)), value=(2021, 2025),
                                      key="u_period", label_visibility="collapsed")
        st.markdown("1번 질문에만 적용된다.")
        st.markdown("#### 바로가기")
        st.markdown("- [1. 시장 전체와 고급 브랜드](#q1)\n- [2. 고급 브랜드별 차이](#q2)\n"
                    "- [3. 수입 전기차](#q3)\n- [집계 기준·출처](#src)")

    st.title("소득이 늘어난 해, 수입차 등록도 늘었을까?")
    st.markdown("<p class='subtitle'>수입 승용차 전체에서 고급 브랜드와 테슬라 등 전기차까지 비교한다.</p>",
                unsafe_allow_html=True)

    years = list(range(start, end + 1))
    valid = [y for y in years if frame.loc[y, ["GNI증가율", "수입증감률", "고급증감률"]].notna().all()]
    period_label = f"{start}년" if start == end else f"{start}–{end}년"
    mixed = [str(y) for y in valid
             if all(np.sign(frame.loc[y, c]) != np.sign(frame.loc[y, "GNI증가율"]) for c in ["수입증감률", "고급증감률"])]

    # 한 문장 답
    if not valid:
        st.markdown(f"<div class='result'><strong>선택한 기간으로는 세 지표를 함께 비교할 수 없다.</strong>"
                    f"<span>{period_label}은 고급 브랜드 공통 13개의 전년({start - 1}년) 자료가 없어 전년 대비를 계산할 수 없다. "
                    "2022년 이후가 들어가도록 기간을 넓혀야 한다.</span></div>", unsafe_allow_html=True)
    else:
        sub = frame.loc[valid]
        up = sub[sub["GNI증가율"] > 0]
        n_imp, n_lux = int((up["수입증감률"] > 0).sum()), int((up["고급증감률"] > 0).sum())
        headline = (f"소득이 증가한 {len(up)}개 해 중, 수입 승용차 등록은 {n_imp}개 해, 고급 브랜드 등록은 {n_lux}개 해에 함께 늘었다."
                    if len(up) else "선택한 기간에는 소득이 증가한 해가 없다.")
        span = f"{valid[0]}년" if len(valid) == 1 else f"{valid[0]}–{valid[-1]}년"
        detail = f"비교한 해는 세 지표 모두 전년 대비를 계산할 수 있는 {span}이다."
        if start == 2021:
            detail += " 2021년은 고급 브랜드 2020년 자료가 없어 빠진다."
        if mixed:
            detail += f" {', '.join(mixed)}년은 소득과 두 등록 지표가 반대로 움직였다."
        detail += " 같이 움직인 해와 엇갈린 해가 섞여 있어 소득만으로 등록 변화를 설명하기 어렵다."
        limit = ("<span class='limit'><b>데이터 한계</b> · 연간 자료라 비교할 해가 적다 · 함께 움직여도 소득이 원인이라는 뜻은 아니다 · "
                 "KAIDA 회원사 등록만 센다(병행수입 제외) · 수입 승용차 전체는 2024년부터 테슬라를 포함한다 · 2025년 소득은 잠정치다</span>")
        st.markdown(f"<div class='result'><strong>{headline}</strong><span>{detail}</span>{limit}</div>",
                    unsafe_allow_html=True)

    # 1. 시장 전체와 고급 브랜드
    st.subheader("1. 시장 전체와 고급 브랜드는 소득과 함께 움직였나?", anchor="q1")
    means1 = "세 막대가 0% 기준선의 같은 쪽에 있으면 함께 움직인 해다."
    if mixed:
        means1 += f" {', '.join(mixed)}년은 소득과 등록이 반대로 움직여, 소득만으로 등록 변화를 설명하기 어렵다."
    if 2024 in years:
        means1 += " 2024년 수입 승용차 전체의 감소에는 테슬라가 집계에 새로 들어간 영향이 섞여 있다(테슬라를 빼면 −13.8%)."
    explain(f"{period_label} 전년 대비 증감률(%)",
            "1인당 실질 GNI, KAIDA 수입 승용차 전체, 고급 브랜드 공통 13개가 해마다 전년보다 몇 % 늘거나 줄었는지",
            means1)
    show(yoy_bars(frame, years, style, pct), "u_yoy")
    table = pd.DataFrame({
        "지표": ["1인당 실질 GNI (만 원)", "수입 승용차 전체 · KAIDA (대)", "고급 브랜드 공통 13개 (대)"],
        **{f"{y}년": [f"{frame.loc[y, 'GNI']:,.0f}", f"{frame.loc[y, '수입']:,.0f}",
                     f"{frame.loc[y, '고급']:,.0f}"] for y in years},
    })
    st.dataframe(table, hide_index=True, width="stretch")

    with st.expander("참고 · 전국 자동차 신규등록(화물·승합 포함 전 차종)"):
        market = h["market"]
        st.dataframe(pd.DataFrame({"연도": [f"{y}년" for y in market.index],
                                   "전국 신규등록(대)": [f"{v:,}" for v in market.values],
                                   "전년 대비": ["—"] + [pct(v) for v in (100 * market.pct_change()).iloc[1:]]}),
                     hide_index=True)
        st.markdown("국토교통부 전 차종(국산 포함) 신규등록이다. 본문의 수입 승용차와 대상이 달라 비교에는 쓰지 않는다.")

    with st.expander("장기 흐름 보기 · 2000–2025년 소득과 수입 승용차", expanded=(focus == "income")):
        explain("2000–2025년 수입 승용차 신규등록과 1인당 실질 GNI",
                "막대는 수입 승용차 등록 대수, 선은 1인당 실질 GNI",
                "26년 동안 소득은 약 2배, 수입 승용차는 약 70배 늘었다. 둘 다 오르는 추세라 수준끼리 비교하면 관계가 과장되므로 아래에서 증가율끼리 비교한다.")
        show(long_run_chart(frame, style), "u_long")
        early, late = frame.loc[2001:2015], frame.loc[2016:2025]
        fe = stats.linregress(early["GNI증가율"], early["수입증감률"])
        fl = stats.linregress(late["GNI증가율"], late["수입증감률"])
        r = lambda v: f"{v:+.2f}".replace("-", "−")
        explain("2001–2025년 소득 증가율과 수입 승용차 등록 증감률",
                "점 하나가 한 해다. 가로는 소득 증가율, 세로는 수입 승용차 등록 증감률, 점선은 구간별 회귀선",
                f"수입차가 퍼지던 2001–2015년에는 소득이 크게 는 해에 등록도 크게 늘었다(r = {r(fe.rvalue)}, p = {fe.pvalue:.3f}). "
                f"비중이 15%를 넘은 2016–2025년에는 관계가 보이지 않는다(r = {r(fl.rvalue)}, p = {fl.pvalue:.2f}). "
                "앞 구간 결과는 2002년 한 해에 크게 기댄다.")
        show(long_scatter(frame, style), "u_scatter")

    # 2. 고급 브랜드별 차이
    st.subheader("2. 고급 수입차 안에서는 어떤 브랜드가 달랐나?", anchor="q2")
    c1, c2, c3, c4 = st.columns([1, 2.2, 2.2, 1])
    year = c1.selectbox("연도", list(range(2025, 2020, -1)), key="u_rank_year")
    seg_options = luxury_groups + [EV_ONLY]
    segs = c2.multiselect("세그먼트", seg_options, default=luxury_groups, key="u_rank_segs")
    seg_keys = [s if s != EV_ONLY else "전기차" for s in segs]
    candidates = [b for g in seg_keys for b in groups[g]]
    picked = c3.multiselect("브랜드(비우면 전체)", candidates, key="u_rank_brands", placeholder="전체 브랜드")
    show_all = c4.toggle("전체 보기", key="u_rank_all")

    brands = picked or candidates
    has_ev = "전기차" in seg_keys
    kind = "고급 + 전기차 전용 브랜드" if has_ev and len(seg_keys) > 1 else ("전기차 전용 브랜드" if has_ev else "고급 수입 브랜드")
    brand_group = {b: g for g, bs in groups.items() for b in bs}
    rows = []
    for brand in brands:
        value = counts.at[year, brand]
        if pd.isna(value):
            continue
        prev = counts.at[year - 1, brand] if year - 1 in counts.index else pd.NA
        growth = 100 * value / prev - 100 if pd.notna(prev) and prev else np.nan
        rows.append({"브랜드": brand, "대수": int(value), "세그먼트": brand_group[brand],
                     "전년대비": pct(growth) if pd.notna(growth) else "계산 불가", "증감": growth})
    ranked = pd.DataFrame(rows)
    if ranked.empty:
        st.info("선택한 조건에서 등록이 확인된 브랜드가 없다.")
    else:
        ranked = ranked.sort_values("대수", ascending=False)
        shown = ranked if show_all else ranked.head(10)
        scope = "전체" if show_all or len(ranked) <= 10 else "상위 10개"
        total = ranked["대수"].sum()
        top2 = ranked.head(2)
        if len(ranked) == 1:
            means2 = f"선택한 조건에서는 {josa(ranked['브랜드'].iloc[0], '만', '만')} 등록이 확인된다."
        else:
            means2 = f"{'·'.join(top2['브랜드'])} 두 브랜드가 순위 대상 합계의 {100 * top2['대수'].sum() / total:.0f}%를 차지한다."
        moved = ranked[(ranked["대수"] >= 1000) & ranked["증감"].notna()]
        if len(moved) >= 2:
            best, worst = moved.loc[moved["증감"].idxmax()], moved.loc[moved["증감"].idxmin()]
            means2 += (f" 1,000대 이상 브랜드 중 전년 대비 {josa(best['브랜드'], '이', '가')}({best['전년대비']}) 가장 많이 늘었고 "
                       f"{josa(worst['브랜드'], '이', '가')}({worst['전년대비']}) 가장 많이 줄었다.")
        explain(f"{year}년 {kind} 신규등록 순위 · {scope}",
                f"{year}년 브랜드별 신규등록 대수(내연기관·하이브리드·전기를 모두 센 브랜드 전체)", means2)
        show(rank_chart(shown, style, C_LUX), "u_rank")

    # 3. 수입 전기차
    st.subheader("3. 수입 전기차에서는 테슬라와 기존 브랜드가 어떻게 달랐나?", anchor="q3")
    full_year = {"2024년": months_of(2024), "2025년": months_of(2025)}
    brand_tab = ev_brand_table(model, full_year)
    bridge_all = counts.at[2025, BRIDGE_BRAND]
    bridge_ev = brand_tab.query("브랜드 == @BRIDGE_BRAND and 기간 == '2025년'")["대수"].iloc[0]
    st.markdown(f"<div class='ev-note'><span>앞에서는 <b>BMW 전체</b>(2025년 {bridge_all:,}대 · 내연기관·하이브리드 포함)를 봤다면, "
                f"여기서는 <b>BMW의 전기 모델</b>(i4·i5·iX 등, 2025년 {bridge_ev:,.0f}대)만 본다. "
                "고급 브랜드는 브랜드 분류, 전기차는 동력원 분류라 두 숫자는 겹치며 더하지 않는다.</span></div>",
                unsafe_allow_html=True)
    y25 = brand_tab[brand_tab["기간"] == "2025년"].set_index("브랜드")["대수"]
    y24 = brand_tab[brand_tab["기간"] == "2024년"].set_index("브랜드")["대수"]
    ranked25 = y25.dropna().sort_values(ascending=False)
    second = ranked25.index[1]
    legacy = brand_tab.query("그룹 == '기존 수입차 브랜드'")["브랜드"].unique()
    legacy_top = y25[legacy].idxmax()
    legacy_up = [b for b in legacy if pd.notna(y24[b]) and pd.notna(y25[b]) and y25[b] > y24[b]]
    explain("2024년 vs 2025년 브랜드별 전기차(BEV) 신규등록",
            "브랜드마다 확인된 BEV 모델의 등록 대수를 두 해 나란히",
            f"테슬라가 2025년 {y25['테슬라']:,.0f}대로 2위 {second}({y25[second]:,.0f}대)의 약 {y25['테슬라'] / y25[second]:.0f}배다. "
            f"기존 브랜드 중 가장 많은 {josa(legacy_top, '은', '는')} {y24[legacy_top]:,.0f} → {y25[legacy_top]:,.0f}대"
            f"({change(y24[legacy_top], y25[legacy_top])})로, 수입 전기차 성장은 테슬라와 전기차 전용 브랜드가 이끌었다."
            + (f" 기존 브랜드 중 늘어난 곳은 {'·'.join(legacy_up)}이다." if legacy_up else ""))
    show(paired_bars(brand_tab, "브랜드", ["2024년", "2025년"], style, [C_EV_LIGHT, C_EV]), "u_ev_brands")

    brand_names = ranked25.index.tolist() + [b for b in y25.index if b not in ranked25.index]
    brand = st.selectbox("모델별로 볼 브랜드", brand_names, index=brand_names.index("테슬라"), key="u_ev_brand")
    model_tab = ev_model_table(model, brand, full_year)
    m25 = model_tab[model_tab["기간"] == "2025년"].set_index("모델")["대수"].dropna()
    if m25.empty:
        means_m = f"{josa(brand, '은', '는')} 2024·2025년에 등록된 BEV 모델이 없어 비교할 값이 없다."
    else:
        top_model = m25.idxmax()
        means_m = (f"2025년 {brand} BEV의 {100 * m25.max() / m25.sum():.0f}%가 {top_model} 한 모델이다"
                   f"({m25.max():,.0f}대 / {m25.sum():,.0f}대).")
    explain(f"{brand} 모델별 BEV 신규등록 · 2024년 vs 2025년",
            f"{brand}의 전기 모델별 등록 대수를 두 해 나란히", means_m)
    show(paired_bars(model_tab, "모델", ["2024년", "2025년"], style, [C_EV_LIGHT, C_EV], height_per=40),
         "u_ev_models")

    st.markdown("##### 최신 월별 흐름 · 2024년 1월–2026년 10월")
    cm1, _ = st.columns([1, 1])
    last_month = cm1.selectbox("비교할 마지막 달", list(range(10, 0, -1)), format_func=lambda m: f"1–{m}월",
                               key="u_ev_month")
    pair = {f"2025년 1–{last_month}월": months_of(2025, last_month), f"2026년 1–{last_month}월": months_of(2026, last_month)}
    pair_tab = ev_brand_table(model, pair)
    a_label, b_label = list(pair)
    sum_a = pair_tab.query("기간 == @a_label")["대수"].sum()
    sum_b = pair_tab.query("기간 == @b_label")["대수"].sum()
    explain(f"{a_label} vs {b_label} 브랜드별 BEV 신규등록",
            "같은 달끼리 짝지어 2026년 최신 흐름을 전년과 비교",
            f"확인된 BEV 합계는 {sum_a:,.0f} → {sum_b:,.0f}대({change(sum_a, sum_b)})로 계속 늘고 있다. "
            "2026년은 소득 자료가 없어 소득과의 관계 설명에는 쓰지 않는다.")
    show(paired_bars(pair_tab, "브랜드", list(pair), style, [C_EV_LIGHT, C_EV]), "u_ev_pair")

    all_months = sorted(model["월"].unique())
    monthly = []
    for month in all_months:
        part = model[(model["브랜드"] == brand) & (model["월"] == month)]
        value, status, _ = ev_status(brand, [month], part)
        monthly.append((month, value, status))
    mdf = pd.DataFrame(monthly, columns=["월", "대수", "상태"])
    fig = go.Figure()
    fig.add_scatter(x=mdf["월"], y=mdf["대수"], mode="lines+markers", name=brand, connectgaps=False,
                    line=dict(color=C_EV, width=2.2), marker=dict(size=6), customdata=mdf["상태"],
                    hovertemplate="%{x} %{y:,}대 (%{customdata})<extra></extra>")
    gaps = mdf[mdf["대수"].isna()]
    if not gaps.empty:
        fig.add_scatter(x=gaps["월"], y=[0] * len(gaps), mode="markers", name="값 없음(0대 아님 · 마우스를 올리면 사유)",
                        marker=dict(symbol="x-thin", size=8, line=dict(color=C_MUTED, width=1.5)),
                        customdata=gaps["상태"], hovertemplate="%{x} %{customdata}<extra></extra>")
    fig.update_xaxes(title=None, type="category", tickangle=-45, nticks=18)
    fig.update_yaxes(title="BEV 신규등록(대)", tickformat=",", rangemode="tozero")
    known = mdf.dropna(subset=["대수"])
    if known.empty:
        means_mon = f"{josa(brand, '은', '는')} 이 기간에 확인된 월별 값이 없다."
    else:
        peak = known.loc[known["대수"].idxmax()]
        means_mon = f"가장 많았던 달은 {month_label(peak['월'])}({peak['대수']:,.0f}대)이다. 달마다 들쭉날쭉해 연간 합계로 비교하는 편이 안정적이다."
    explain(f"{brand} 월별 BEV 신규등록 · 2024년 1월–2026년 10월",
            "선택한 브랜드의 달마다 등록 대수. ×는 값이 없는 달(0대가 아님)", means_mon)
    show(style(fig, 320), "u_ev_monthly")

    # 집계 기준·출처
    st.subheader("집계 기준·출처", anchor="src")
    criteria = st.expander("집계 기준 보기")
    lux_seq = " → ".join(f"{frame.loc[y, '고급']:,.0f}" for y in range(2021, 2026))
    criteria.markdown(
        "- **1인당 실질 GNI**: 국가지표체계(한국은행 국민계정, 2020년 기준년). **2025년은 잠정치**다.\n"
        "- **수입 승용차 전체**: KAIDA 회원사 수입 승용차 신규등록. 병행수입·비회원사는 빠지고, **테슬라는 2024년부터** 들어간다. "
        "공식 합계를 그대로 써서 2023→2024년 −2.9%에는 범위 변경이 섞여 있다(테슬라 29,750대를 빼면 −13.8%).\n"
        f"- **고급 브랜드 공통 13개**: 프리미엄·럭셔리·플래그십·슈퍼카 중 2021–2025년 5년치가 모두 확인된 브랜드 합계({lux_seq}대). "
        "수입 승용차 전체의 일부라 서로 다른 지표다(2025년 307,377대 vs 205,643대). 페라리·재규어는 5년치가 없어 빠지고, "
        "폴스타는 전기차 전용 브랜드로 따로 분류한다. 연도별 순위에는 그해 값이 확인된 브랜드가 모두 들어가 13개 합계와 다를 수 있다.\n"
        "- **BEV**: DataFact 수입 모델 월별 신규등록(2024년 1월–2026년 10월)에서 이름으로 BEV가 확정되는 모델만 센 ‘확인된 BEV 모델 기준’이다. "
        "병행수입·일부 픽업(사이버트럭)이 들어가고, 내연기관과 이름이 같은 전기 트림(포르쉐 마칸, 벤츠 CLA·G클래스, 볼보 XC40)은 빠진다. "
        "5대 미만이라 가려진 ‘비공개’ 칸은 합계에 넣지 않는다(막대에 마우스를 올리면 칸 수가 보인다). KAIDA 전체로 나눈 점유율은 만들지 않는다.\n"
        "- **값이 없는 칸**: ‘미출시’(국내 출시 전) · ‘자료 없음’(발표·표에 없음) · ‘비공개(5대 미만)’ · ‘표에 없음’(그 기간 DataFact 표에 모델이 없음)을 "
        "구분하고 0으로 바꾸지 않는다.\n"
        "- 고급 브랜드(브랜드 분류)와 BEV(동력원 분류)는 겹치므로 더하거나 서로 나눈 점유율로 그리지 않는다. "
        "KAIDA 브랜드 월 합계는 아래 대조에만 쓴다.")
    with criteria:
        st.markdown("**대조 · DataFact BEV 모델 합계 vs KAIDA 브랜드 월 합계(전기차 전용 브랜드)**")
        check = []
        for brand_name in ["테슬라", "폴스타", "BYD"]:
            for y in [2024, 2025]:
                df_rows = model[(model["브랜드"] == brand_name) & (model["연"] == y)]
                df_value, df_status, _ = ev_status(brand_name, months_of(y), df_rows)
                k = kaida[(kaida["브랜드"] == brand_name) & (kaida["기간_시작"].str[:4] == str(y))]
                k_value = k["신규등록_대수"].sum(min_count=1)
                check.append({"브랜드": brand_name, "연도": f"{y}년", "DataFact(확인된 BEV 모델)": fmt_count(df_value, df_status),
                              "KAIDA 브랜드 월 합계": f"{k_value:,.0f}대" if pd.notna(k_value) else "자료 없음",
                              "차이": pct(100 * df_value / k_value - 100) if pd.notna(df_value) and pd.notna(k_value) and k_value else "—"})
        st.dataframe(pd.DataFrame(check), hide_index=True, width="stretch")
        st.markdown("DataFact는 병행수입을 포함하고 KAIDA는 회원사 수입분만 세서 조금 다르다. 자세한 검증은 저장소의 data/EV_DATA.md에 있다.")
    links = [(k, v) for k, v in h["sources"].items() if "국민총소득" not in k] + income_page.SOURCES + [
        ("수입 BEV 모델별 신규등록 · DataFact 월별 순위(예: 2025년 12월)", "https://datafact.org/release/2025-12/rank"),
        ("KAIDA 통계센터 승용 신규등록(브랜드 월별요약)", "https://www.kaida.co.kr/ko/statistics/NewRegistList.do")]
    with st.expander("출처 보기"):
        st.markdown("\n".join(f"- [{label}]({url})" for label, url in links))

    # 예전 /income · /ev 링크로 들어오면 해당 내용으로 스크롤한다.
    if focus:
        anchor = {"income": "q1", "ev": "q3"}[focus]
        components.html(
            "<script>setTimeout(()=>{const e=window.parent.document.getElementById('" + anchor + "');"
            "if(e){e.scrollIntoView({behavior:'smooth',block:'start'});}},900);</script>", height=0)
