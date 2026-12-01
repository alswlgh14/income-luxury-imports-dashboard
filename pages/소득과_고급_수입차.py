import pandas as pd
import plotly.graph_objects as go
import streamlit as st

YEARS = [2022, 2023, 2024, 2025]
GROUPS = {
    "프리미엄": ["메르세데스-벤츠", "BMW", "아우디", "렉서스", "볼보", "캐딜락", "링컨", "폴스타"],
    "럭셔리": ["포르쉐", "랜드로버", "재규어", "마세라티"],
    "플래그십·슈퍼카": ["롤스로이스", "벤틀리", "페라리", "람보르기니"],
}
GROUP_COLORS = {"프리미엄": "#75AAD7", "럭셔리": "#E4A569", "플래그십·슈퍼카": "#B59ADD"}
BRAND_GROUP = {brand: group for group, brands in GROUPS.items() for brand in brands}
# KAIDA annual releases. None means that the release did not report a value.
REGISTRATIONS = {
    "메르세데스-벤츠": [80976, 76697, 66400, 68467],
    "BMW": [78545, 77395, 73754, 77127],
    "아우디": [21402, 17868, 9304, 11001],
    "렉서스": [7592, 13561, 13969, 14891],
    "볼보": [14431, 17018, 15051, 14903],
    "캐딜락": [977, 975, 666, 785],
    "링컨": [2548, 1658, 2189, 1127],
    "폴스타": [2794, 1654, 800, 2957],
    "포르쉐": [8963, 11355, 8284, 10746],
    "랜드로버": [3113, 5019, 4437, 5255],
    "재규어": [163, 54, None, None],
    "마세라티": [554, 434, 251, 304],
    "롤스로이스": [234, 276, 183, 166],
    "벤틀리": [775, 810, 400, 393],
    "페라리": [None, None, None, 354],
    "람보르기니": [403, 431, 487, 478],
}
COUNTS = pd.DataFrame(REGISTRATIONS, index=YEARS, dtype="Int64")
GNI = pd.Series([4151, 4219, 4399, 4496], index=YEARS)
GNI_GROWTH = pd.Series([-0.3, 1.6, 4.3, 2.2], index=YEARS)
MARKET = pd.Series([1692145, 1759561, 1645998, 1695353], index=YEARS)
MARKET_NAME = "전국 자동차 신규등록"
GNI_NAME = "1인당 실질 국민총소득"
SELECTED_NAME = "선택 브랜드 신규등록"

SOURCES = {
    "KAIDA 2022년": "https://www.kaida.co.kr/ko/kaida/bbsView.do?articleNo=221&articleSeq=55280&bbsType=kaida&boardSeq=15&pageIndex=1&searchCondition=0&searchKeyword=",
    "KAIDA 2023년 발표 인용": "https://view.mk.co.kr/car-tech/article/47545/",
    "KAIDA 2024년 발표 인용": "https://www.globalepic.co.kr/view.php?ud=20250106120128296648439a4874_29",
    "KAIDA 2025년 발표 인용": "https://www.autoview.co.kr/ko-kr/articles/98637",
    "1인당 실질 국민총소득 · 국가지표체계": "https://www.index.go.kr/unity/potal/eNara/sub/showStblGams3.do?freq=Y&idx_cd=8086&period=N&stts_cd=422101",
    "전국 자동차 신규등록 · 국회예산정책처, 국토교통부": "https://www.nabo.go.kr/board/file/down.do?fid=33319731",
}


def layout(fig, height=330):
    fig.update_layout(
        height=height,
        margin=dict(l=8, r=22, t=45, b=12),
        legend=dict(orientation="h", y=1.03, yanchor="bottom"),
        hoverlabel=dict(namelength=-1),
    )
    return fig


def trend_chart(years, totals):
    fig = go.Figure()
    series = [
        (GNI_NAME, GNI, "만 원", "#E4A569"),
        (MARKET_NAME, MARKET, "대", "#A8ADB8"),
    ]
    if totals is not None:
        series.append((SELECTED_NAME, totals, "대", "#75AAD7"))

    for name, values, unit, color in series:
        visible = values.loc[years]
        fig.add_scatter(
            x=years, y=(100 * visible / visible.iloc[0]).tolist(), name=name,
            customdata=visible.tolist(), mode="lines+markers",
            line=dict(color=color, width=3), marker=dict(size=8),
            hovertemplate="%{x}년 · %{customdata:,.0f}" + unit + "<br>지수 %{y:.1f}<extra>%{fullData.name}</extra>",
        )

    fig.add_hline(y=100, line_dash="dot", line_color="#858C97", opacity=0.55)
    fig.update_xaxes(tickvals=years, ticksuffix="년")
    fig.update_yaxes(title=f"{years[0]}년 = 100")
    return layout(fig)


def growth_comparison_chart(points, totals):
    fig = go.Figure()
    series = [(MARKET_NAME, MARKET, "#A8ADB8", "diamond")]
    if totals is not None:
        series.append((SELECTED_NAME, totals, "#75AAD7", "circle"))

    income = GNI_GROWTH.loc[points]
    growth = [(name, (100 * values.pct_change()).loc[points], color, symbol)
              for name, values, color, symbol in series]
    if totals is not None:
        for year in points:
            fig.add_shape(
                type="line", x0=growth[0][1].at[year], x1=growth[1][1].at[year],
                y0=year, y1=year, line=dict(color="#747D8B", width=3), layer="below",
            )

    correlations = []
    for name, changes, color, symbol in growth:
        fig.add_scatter(
            x=changes.tolist(), y=points, name=name, mode="markers+text",
            customdata=income.tolist(), text=[f"{value:+.1f}%" for value in changes],
            textposition="top center" if symbol == "diamond" else "bottom center",
            cliponaxis=False,
            marker=dict(size=11, symbol=symbol, color=color),
            hovertemplate="%{y}년<br>실질 GNI %{customdata:+.1f}%<br>등록 %{x:+.1f}%<extra>%{fullData.name}</extra>",
        )
        if len(points) >= 3 and changes.nunique() >= 2:
            correlations.append(f"{name} r = {income.corr(changes):+.2f}")

    if not points:
        fig.add_annotation(x=0.5, y=0.5, xref="paper", yref="paper", showarrow=False,
                           text="표시 기간에 전년 대비 비교가 가능한 연도가 없어요.")
        fig.update_xaxes(visible=False)
        fig.update_yaxes(visible=False)
    else:
        values = [0, *(value for _, changes, _, _ in growth for value in changes)]
        padding = max(1.0, 0.15 * (max(values) - min(values)))
        fig.add_vline(x=0, line_dash="dot", line_color="#9098A4", layer="below")
        fig.update_xaxes(title="전년 대비 신규등록 증감률", ticksuffix="%",
                         zeroline=False, range=[min(values) - padding, max(values) + padding])
        fig.update_yaxes(
            tickvals=points, ticktext=[f"{year}년<br>실질 GNI {income.at[year]:+.1f}%" for year in points],
            range=[points[-1] + 0.55, points[0] - 0.55], showgrid=False, automargin=True,
        )
    return layout(fig), correlations


BRAND_YEARS = [2023, 2024, 2025]
BRAND_PATTERNS = {2023: "/", 2024: ".", 2025: ""}
BRAND_FONT = "Malgun Gothic, Apple SD Gothic Neo, Noto Sans CJK KR, sans-serif"
BRAND_HOVER = (
    "<b>%{customdata[0]}</b><br>%{customdata[1]}년 · %{customdata[2]:,d}대"
    "<br>%{customdata[3]}<br>전년 대비 %{customdata[4]}<extra></extra>"
)
BRAND_HOVER_COLUMNS = ["브랜드", "연도", "신규등록대수", "세그먼트", "증감률"]


@st.cache_data
def load_brand_data():
    # 2025년 막대그래프에 포함된 15개 브랜드를 비교 대상으로 사용합니다.
    counts = COUNTS.loc[BRAND_YEARS, COUNTS.loc[2025].notna()]
    data = (
        counts.rename_axis("연도").reset_index()
        .melt(id_vars="연도", var_name="브랜드", value_name="신규등록대수")
        .sort_values(["브랜드", "연도"])
    )
    data["세그먼트"] = data["브랜드"].map(BRAND_GROUP)
    previous = data.groupby("브랜드")["신규등록대수"].shift()
    growth = 100 * (data["신규등록대수"] / previous.where(previous.gt(0)) - 1)
    data["증감률"] = growth.map(lambda value: f"{value:+.1f}%" if pd.notna(value) else "-")
    return data


def brand_bar(rows, name, colors, pattern=""):
    return go.Bar(
        name=name, orientation="h", x=rows["신규등록대수"].astype(int).tolist(),
        y=rows["브랜드"].tolist(),
        marker=dict(color=colors, pattern=dict(shape=pattern)),
        texttemplate="%{x:,d}대", textposition="outside", cliponaxis=False,
        customdata=rows[BRAND_HOVER_COLUMNS].to_numpy(), hovertemplate=BRAND_HOVER,
    )


def brand_style(fig, height):
    fig.update_layout(template="plotly_dark", font=dict(family=BRAND_FONT))
    return layout(fig, height)


def show_brand_explorer(config):
    st.subheader("브랜드별 신규등록대수")
    st.caption("이 섹션의 필터는 순위·도넛·추이 차트에 적용돼요.")
    data = load_brand_data()
    segment_col, brand_col = st.columns([1, 2])
    groups = segment_col.multiselect("세그먼트", list(GROUPS), default=list(GROUPS))
    options = sorted(data["브랜드"].unique())
    brands = brand_col.multiselect("브랜드", options, default=options)
    filtered = data[data["세그먼트"].isin(groups) & data["브랜드"].isin(brands)]
    if filtered.empty:
        st.info("비교할 세그먼트와 브랜드를 선택해 주세요.")
        return

    ranking_tab, trend_tab = st.tabs(["순위·연도 비교", "브랜드별 추이"])
    with ranking_tab:
        year_col, toggle_col = st.columns([3, 1])
        compare_label = "3개년 한눈에 보기"
        year = year_col.radio(
            "등록 연도", [*BRAND_YEARS, compare_label], index=2, horizontal=True,
            format_func=lambda value: f"{value}년" if isinstance(value, int) else value,
        )
        show_all = toggle_col.toggle("전체 브랜드 보기")
        compare = year == compare_label
        period = filtered if compare else filtered[filtered["연도"].eq(year)]
        missing = period.loc[period["신규등록대수"].isna(), ["브랜드", "연도"]]
        if not missing.empty:
            labels = [f"{brand} {missing_year}년" for brand, missing_year in missing.itertuples(index=False, name=None)]
            st.caption("등록대수 미확인 · " + ", ".join(labels))
        available = period.dropna(subset=["신규등록대수"])
        if available.empty:
            st.info("선택한 조건에서 확인된 등록대수가 없어요.")
        else:
            ranking = available.groupby("브랜드")["신규등록대수"].sum().sort_values(ascending=False, kind="stable")
            order = (ranking if show_all else ranking.head(10)).index.tolist()
            shown = available[available["브랜드"].isin(order)]
            bar_col, donut_col = st.columns([2.4, 1], gap="large")
            with bar_col:
                fig = go.Figure()
                if compare:
                    st.caption("3개년 확인분 합계 순 · 파랑 프리미엄 / 주황 럭셔리 / 보라 플래그십·슈퍼카")
                    for plot_year in BRAND_YEARS:
                        rows = shown[shown["연도"].eq(plot_year)]
                        if not rows.empty:
                            fig.add_trace(brand_bar(rows, f"{plot_year}년", rows["세그먼트"].map(GROUP_COLORS).tolist(), BRAND_PATTERNS[plot_year]))
                else:
                    for group, color in GROUP_COLORS.items():
                        rows = shown[shown["세그먼트"].eq(group)]
                        if not rows.empty:
                            fig.add_trace(brand_bar(rows, group, color))
                fig.update_layout(barmode="group" if compare else "overlay")
                fig.update_yaxes(categoryorder="array", categoryarray=order, autorange="reversed", automargin=True)
                fig.update_xaxes(
                    title="신규등록대수", range=[0, float(data["신규등록대수"].max()) * 1.22],
                    fixedrange=True, tickformat=",d", ticksuffix="대",
                )
                st.plotly_chart(brand_style(fig, max(360, len(order) * (69 if compare else 32) + 100)),
                                theme=None, config=config, key="imports_brands")
            with donut_col:
                st.markdown("**세그먼트별 등록 비중**")
                st.caption("왼쪽에 표시된 브랜드 기준" + (" · 3개년 확인분 합계" if compare else ""))
                totals = shown.groupby("세그먼트")["신규등록대수"].sum()
                totals = totals.reindex(GROUP_COLORS).dropna()
                totals = totals[totals.gt(0)]
                if totals.empty:
                    st.info("비중을 계산할 등록대수가 없어요.")
                else:
                    donut = go.Figure(go.Pie(
                        labels=totals.index.tolist(), values=totals.astype(int).tolist(),
                        marker=dict(colors=[GROUP_COLORS[group] for group in totals.index]),
                        hole=0.64, sort=False, textinfo="percent",
                        hovertemplate="%{label}<br>%{value:,d}대 · %{percent}<extra></extra>",
                    ))
                    donut.add_annotation(x=0.5, y=0.5, xref="paper", yref="paper",
                                         text=f"{int(totals.sum()):,}대", showarrow=False)
                    brand_style(donut, 320)
                    donut.update_layout(legend=dict(y=-0.07, yanchor="top"))
                    st.plotly_chart(donut, theme=None, config=config, key="imports_donut")

    with trend_tab:
        log_scale = st.toggle("로그 스케일")
        st.caption("범례를 더블클릭하면 해당 브랜드만 볼 수 있어요. 미확인 수치는 빈 구간으로 표시해요.")
        if log_scale:
            st.caption("로그 축에서는 0대인 지점이 표시되지 않아요.")
        fig = go.Figure()
        dashes = ["solid", "dash", "dot", "dashdot", "longdash", "longdashdot"]
        for index, (brand, rows) in enumerate(filtered.groupby("브랜드")):
            values = rows["신규등록대수"]
            fig.add_scatter(
                name=brand, x=rows["연도"].tolist(),
                y=[int(value) if pd.notna(value) and (not log_scale or value > 0) else None for value in values],
                mode="lines+markers", connectgaps=False,
                line=dict(color=GROUP_COLORS[BRAND_GROUP[brand]], dash=dashes[index % len(dashes)]),
                customdata=[tuple(None if pd.isna(value) else value for value in row)
                            for row in rows[BRAND_HOVER_COLUMNS].itertuples(index=False, name=None)], hovertemplate=BRAND_HOVER,
            )
        fig.update_xaxes(tickvals=BRAND_YEARS, ticksuffix="년")
        fig.update_yaxes(title="신규등록대수", type="log" if log_scale else "linear", tickformat=",d")
        brand_style(fig, 530)
        fig.update_layout(hovermode="closest", legend=dict(itemdoubleclick="toggleothers"))
        st.plotly_chart(fig, theme=None, config=config, key="imports_brand_trends")


def group_change_chart(comparable, start, end):
    fig = go.Figure()
    groups = [group for group, brands in GROUPS.items() if any(brand in comparable for brand in brands)]
    if not groups or start == end:
        fig.add_annotation(
            x=0.5, y=0.5, xref="paper", yref="paper", showarrow=False,
            text="두 연도와 비교 가능한 브랜드를 선택하면 그룹별 변화가 표시돼요.",
        )
        fig.update_xaxes(visible=False)
        fig.update_yaxes(visible=False)
        return layout(fig, 235)

    changes = COUNTS.loc[end, comparable] - COUNTS.loc[start, comparable]
    changes = [sum(changes[brand] for brand in comparable if BRAND_GROUP[brand] == group)
               for group in groups]
    fig.add_waterfall(
        x=[*groups, "전체 변화"], y=[*changes, sum(changes)],
        measure=["relative"] * len(groups) + ["total"],
        text=[f"{change:+,}대" for change in [*changes, sum(changes)]],
        textposition="outside", cliponaxis=False,
        connector=dict(line=dict(color="#818895", dash="dot")),
        increasing=dict(marker=dict(color="#78B5A4")),
        decreasing=dict(marker=dict(color="#E4A569")),
        totals=dict(marker=dict(color="#75AAD7")),
        hovertemplate="%{x}<br>%{text}<extra></extra>",
    )
    fig.update_yaxes(title="신규등록대수 변화", tickformat=",d", zeroline=True)
    return layout(fig, 300)


def main():
    st.set_page_config(page_title="소득과 고급 수입차", layout="wide")
    st.title("국민소득이 늘어난 해, 고급 수입차도 더 많이 등록됐을까?")
    st.caption("2022–2025년 전국 자동차 신규등록과 1인당 실질 국민총소득")

    start, end = st.sidebar.select_slider("비교 기간", options=YEARS, value=(2022, 2025),
                                          format_func=lambda year: f"{year}년")
    groups = st.sidebar.multiselect("브랜드 그룹", list(GROUPS), default=list(GROUPS))
    options = [brand for group in groups for brand in GROUPS[group]]
    brands = st.sidebar.multiselect(
        "브랜드 좁히기", options, placeholder="선택한 그룹의 모든 브랜드",
        help="비워 두면 선택한 그룹의 모든 브랜드를 표시해요.",
    )
    if not groups:
        st.info("사이드바에서 비교할 그룹을 선택해 주세요.")
        return

    brands = brands or options
    years = list(range(start, end + 1))
    selected = COUNTS[brands]
    comparable = selected.columns[selected.notna().all()].tolist()
    totals = selected[comparable].sum(axis=1).astype(float) if comparable else None
    latest = selected.loc[end]
    reported = latest.dropna()
    missing = latest[latest.isna()].index.tolist()

    income_card, market_card, brand_card = st.columns(3)
    income_card.metric(f"{end}년 1인당 실질 GNI", f"{GNI.at[end]:,}만 원", f"{GNI_GROWTH.at[end]:+.1f}% 전년 대비")
    market_card.metric(f"{end}년 전국 신규등록", f"{MARKET.at[end]:,}대")
    brand_card.metric(
        f"{end}년 선택 브랜드 · {len(reported)}/{len(brands)}개 확인",
        f"{int(reported.sum()):,}대" if len(reported) else "미확인",
    )
    excluded = [brand for brand in brands if brand not in comparable]
    if excluded:
        st.caption(
            "추세와 상관관계에는 4년치가 모두 확인된 브랜드만 집계했어요. "
            f"선택한 {len(brands)}개 중 {len(comparable)}개가 해당해요. "
            f"{', '.join(excluded)}의 확인된 수치는 브랜드별 차트와 데이터 표에서 볼 수 있어요."
        )

    config = {"displayModeBar": False}
    st.subheader("소득과 등록대수의 움직임")
    st.plotly_chart(trend_chart(years, totals), config=config, key="imports_trend")
    st.caption("선택한 첫해를 100으로 맞췄어요. 전국 수치는 승용·승합·화물·특수차를 포함하고, 브랜드별 수치는 수입 승용차 집계예요.")

    st.subheader("소득이 늘어난 해, 자동차 등록은 얼마나 바뀌었을까?")
    points = [year for year in years if year > YEARS[0]]
    comparison, correlations = growth_comparison_chart(points, totals)
    st.plotly_chart(comparison, config=config, key="imports_growth_comparison")
    if correlations:
        st.caption("피어슨 상관계수 · " + " / ".join(correlations) + f" · 비교 연도 {len(points)}개")
    st.caption("왼쪽의 실질 GNI는 1인당 소득의 전년 대비 증가율이에요. 두 점 사이가 멀수록 그해 전국과 선택 브랜드의 등록 증감률 차이가 커요. 관측 연도가 최대 3개라 상관계수는 참고용이에요.")

    show_brand_explorer(config)

    st.subheader(f"{start}년에서 {end}년까지, 어느 그룹이 얼마나 바뀌었을까?")
    st.plotly_chart(group_change_chart(comparable, start, end), config=config, key="imports_groups")
    st.caption("4년치가 확인된 선택 브랜드의 감소분과 증가분을 더하면 오른쪽 전체 변화가 돼요.")

    with st.expander("연도별 데이터와 출처"):
        table = selected.loc[years].T
        table.columns = [f"{year}년" for year in years]
        table.insert(0, "그룹", [BRAND_GROUP[brand] for brand in table.index])
        st.dataframe(table.astype("string").fillna("미확인"))
        st.caption("그룹 분류는 이 프로젝트의 기준이에요. 2025년 국민총소득은 잠정치예요.")
        st.markdown("\n".join(f"- [{label}]({url})" for label, url in SOURCES.items()))


main()
