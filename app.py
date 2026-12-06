import hashlib
import math
import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

# 같은 폴더의 ev_page.py를 실행 위치와 상관없이 불러와요.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import importlib  # noqa: E402

import ev_page  # noqa: E402
import income_page  # noqa: E402

# 실행 중인 서버에서도 페이지 파일을 고치면 바로 반영되도록, 매 실행마다 다시 읽어요(파일이 작아 부담 없어요).
ev_page = importlib.reload(ev_page)
income_page = importlib.reload(income_page)
import unified_page  # noqa: E402
unified_page = importlib.reload(unified_page)

YEARS = [2021, 2022, 2023, 2024, 2025]
GROUPS = {
    "프리미엄": ["메르세데스-벤츠", "BMW", "아우디", "렉서스", "볼보", "캐딜락", "링컨"],
    "럭셔리": ["포르쉐", "랜드로버", "재규어", "마세라티"],
    "플래그십·슈퍼카": ["롤스로이스", "벤틀리", "페라리", "람보르기니"],
    "전기차": ["테슬라", "폴스타", "BYD"],
}
# 고급 수입차 = 앞의 세 세그먼트. 전기차는 성장 요인이 달라 '전기차 비교' 탭에서 따로 봐요.
LUXURY_GROUPS = ["프리미엄", "럭셔리", "플래그십·슈퍼카"]
# 세그먼트 색은 이 네 가지로만 쓰고, 세그먼트가 아닌 지표에는 쓰지 않아요.
GROUP_COLORS = {"프리미엄": "#2F6DB5", "럭셔리": "#E07B28", "플래그십·슈퍼카": "#7B52C1", "전기차": "#C2418F"}
# 국내 출시 연도: 그 전 해는 '미확인'이 아니라 '미출시'로 적어요.
LAUNCH = {"폴스타": 2022, "BYD": 2025}
BRAND_GROUP = {brand: group for group, brands in GROUPS.items() for brand in brands}
# KAIDA annual releases (테슬라 2021–2022년은 카이즈유 집계 인용). None means that the release did not report a value.
REGISTRATIONS = {
    "메르세데스-벤츠": [76152, 80976, 76697, 66400, 68467],
    "BMW": [65669, 78545, 77395, 73754, 77127],
    "아우디": [25615, 21402, 17868, 9304, 11001],
    "렉서스": [9752, 7592, 13561, 13969, 14891],
    "볼보": [15053, 14431, 17018, 15051, 14903],
    "캐딜락": [987, 977, 975, 666, 785],
    "링컨": [3627, 2548, 1658, 2189, 1127],
    "포르쉐": [8431, 8963, 11355, 8284, 10746],
    "랜드로버": [3220, 3113, 5019, 4437, 5255],
    "재규어": [338, 163, 54, None, None],
    "마세라티": [842, 554, 434, 251, 304],
    "롤스로이스": [225, 234, 276, 183, 166],
    "벤틀리": [506, 775, 810, 400, 393],
    "페라리": [None, None, None, None, 354],
    "람보르기니": [353, 403, 431, 487, 478],
    "테슬라": [17828, 14571, 16461, 29750, 59916],
    "폴스타": [None, 2794, 1654, 800, 2957],
    "BYD": [None, None, None, None, 6107],
}
COUNTS = pd.DataFrame(REGISTRATIONS, index=YEARS, dtype="Int64")
GNI = pd.Series([4164, 4151, 4219, 4399, 4496], index=YEARS)
GNI_GROWTH = pd.Series([4.0, -0.3, 1.6, 4.3, 2.2], index=YEARS)
MARKET = pd.Series([1743212, 1692145, 1759561, 1645998, 1695353], index=YEARS)

# 세그먼트와 무관한 세 지표: 무채색 계열 + 청록, 모양(마커·패턴)으로도 구분해요.
GNI_NAME, GNI_COLOR, GNI_SYMBOL = "1인당 실질 GNI", "#192638", "square"
MARKET_NAME, MARKET_COLOR, MARKET_SYMBOL = "전국 신규등록(전 차종)", "#98A4B3", "diamond"
SELECTED_COLOR, SELECTED_SYMBOL = "#0F8A7E", "circle"

FONT = "Malgun Gothic, Apple SD Gothic Neo, Noto Sans CJK KR, sans-serif"
# 리포트 테마(.streamlit/config.toml)와 같은 값: 짙은 남색 글자, 회청색 보조 글자, 옅은 격자선.
INK, MUTED, GRID, LINE = "#192638", "#5B6B80", "#E8EDF3", "#D9E1EB"
UP_COLOR, DOWN_COLOR = "#1F7A4D", "#B4392F"
CONFIG = {"displayModeBar": False}

SOURCES = {
    "KAIDA 2021년": "https://www.kaida.co.kr/en/kaida/bbsView.do?articleNo=138&articleSeq=54346&bbsType=&boardSeq=17&pageIndex=1&searchCondition=0&searchKeyword=",
    "KAIDA 2022년": "https://www.kaida.co.kr/ko/kaida/bbsView.do?articleNo=221&articleSeq=55280&bbsType=kaida&boardSeq=15&pageIndex=1&searchCondition=0&searchKeyword=",
    "KAIDA 2023년 발표 인용": "https://view.mk.co.kr/car-tech/article/47545/",
    "KAIDA 2024년 발표 인용": "https://www.globalepic.co.kr/view.php?ud=20250106120128296648439a4874_29",
    "KAIDA 2025년 발표 인용": "https://www.autoview.co.kr/ko-kr/articles/98637",
    "테슬라 2021년 · 아주경제(KAIDA·카이즈유)": "https://www.ajunews.com/view/20220119155528898",
    "테슬라 2022년 · KED Global(카이즈유)": "http://www.kedglobal.com/newsAmp/ked202304120025",
    "테슬라 2023년 · 시사저널e(카이즈유)": "https://www.sisajournal-e.com/news/articleView.html?idxno=424425",
    "테슬라 2024년 · CEO스코어데일리(KAIDA)": "https://ceoscoredaily.com/page/view/2025010810585864695",
    "테슬라·BYD 2025년 · OSEN(KAIDA)": "https://www.osen.co.kr/article/G1112723724",
    "1인당 실질 국민총소득 · 국가지표체계": "https://www.index.go.kr/unity/potal/eNara/sub/showStblGams3.do?freq=Y&idx_cd=8086&period=N&stts_cd=422101",
    "전국 자동차 신규등록 · 국회예산정책처, 국토교통부": "https://www.nabo.go.kr/board/file/down.do?fid=33319731",
}


def style(fig, height, legend=True):
    """모든 차트를 리포트 테마(흰 카드, 남색 글자, 옅은 격자선, 흰 툴팁)로 맞춰요."""
    fig.update_layout(
        template="plotly_white", paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF",
        font=dict(family=FONT, color=INK, size=13), height=height,
        margin=dict(l=8, r=24, t=40 if legend else 12, b=12), showlegend=legend,
        legend=dict(orientation="h", x=0, y=1.02, yanchor="bottom", title=None,
                    font=dict(size=12, color=INK)),
        hoverlabel=dict(namelength=-1, bgcolor="#FFFFFF", bordercolor=LINE,
                        font=dict(family=FONT, color=INK, size=12)),
    )
    axis = dict(gridcolor=GRID, linecolor=LINE, zerolinecolor="#A9B4C2", title_font_color=MUTED,
                tickfont=dict(color=MUTED))
    fig.update_xaxes(**axis)
    fig.update_yaxes(**axis)
    return fig


def show(fig, key):
    # 그림 내용이 바뀔 때만 키가 바뀌어 차트를 새로 그려요. 그래서 처음 열 때와 필터로
    # 데이터가 바뀔 때 등장 애니메이션(PAGE_CSS)이 다시 재생되고, 그대로인 차트는 가만히 있어요.
    signature = hashlib.md5(fig.to_json().encode("utf-8")).hexdigest()[:10]
    # 새로 그리는 짧은 순간에 차트 자리가 접혀 화면이 튀지 않도록, 고정 이름의 상자에 높이를 잡아 둬요.
    # (16px = 차트 카드의 위아래 여백과 테두리)
    st.html(f"<style>.st-key-chartbox_{key} {{ min-height: {(fig.layout.height or 450) + 16}px; }}</style>")
    with st.container(key=f"chartbox_{key}"):
        st.plotly_chart(fig, theme=None, config=CONFIG, key=f"{key}-{signature}", width="stretch")


def basis(text):
    """차트 바로 위에 그 차트의 기간·집계 대상을 적어요."""
    st.caption(f"**읽는 기준** · {text}")


def pct(value):
    # 작은 글씨에서도 보이도록 하이픈 대신 마이너스 기호(−)를 써요.
    return f"{value:+.1f}%".replace("-", "−")


def signed_count(value):
    return f"{value:+,}대".replace("-", "−")


def status_label(brand, year):
    """값이 없는 해: 국내 출시 전이면 '미출시', 아니면 '미확인'."""
    return "미출시" if brand in LAUNCH and year < LAUNCH[brand] else "미확인"


# ① 흐름 ─────────────────────────────────────────────────────────────

def trend_chart(years, totals, total_name):
    series = [
        (GNI_NAME, GNI, "만 원", GNI_COLOR, GNI_SYMBOL, "solid"),
        (MARKET_NAME, MARKET, "대", MARKET_COLOR, MARKET_SYMBOL, "dash"),
    ]
    if totals is not None:
        series.append((total_name, totals, "대", SELECTED_COLOR, SELECTED_SYMBOL, "solid"))
    return index_chart(years, series)


def index_chart(years, series):
    """여러 지표를 첫해 = 100으로 맞춘 선 차트. series = (이름, 값, 단위, 색, 마커, 선 모양)."""
    fig = go.Figure()
    for name, values, unit, color, symbol, dash in series:
        visible = values.loc[years].astype(float)
        index = (100 * visible / visible.iloc[0]).round(1)
        fig.add_scatter(
            x=years, y=index.tolist(), name=name, customdata=visible.tolist(),
            mode="lines+markers+text", cliponaxis=False,
            text=[""] * (len(years) - 1) + [f"{index.iloc[-1]:.0f}"],
            textposition="middle right", textfont=dict(color=color, size=13),
            line=dict(color=color, width=3, dash=dash), marker=dict(size=9, symbol=symbol),
            hovertemplate="%{x}년 · %{customdata:,.0f}" + unit + "<br>지수 %{y:.1f}<extra>%{fullData.name}</extra>",
        )

    fig.add_hline(y=100, line_dash="dot", line_color="#9CA3AF")
    fig.update_xaxes(tickvals=years, ticktext=[f"{year}년" for year in years],
                     range=[years[0] - 0.2, years[-1] + 0.35], showgrid=False)
    fig.update_yaxes(title=f"지수 ({years[0]}년 = 100)")
    return style(fig, 340)


# ② 같은 해의 전년 대비 변화 ─────────────────────────────────────────

def yoy_chart(points, totals, total_name):
    series = [
        (f"{GNI_NAME} 증가율", GNI_GROWTH.loc[points], GNI_COLOR, ""),
        (f"{MARKET_NAME} 증감률", (100 * MARKET.pct_change()).loc[points], MARKET_COLOR, "/"),
    ]
    if totals is not None:
        series.append((f"{total_name} 증감률", (100 * totals.pct_change()).loc[points], SELECTED_COLOR, ""))
    return change_bars(points, series)


def change_bars(points, series):
    """같은 해의 전년 대비 변화율 막대. series = (이름, 변화율, 색, 무늬)."""
    fig = go.Figure()
    values = [0.0]
    for name, changes, color, pattern in series:
        values.extend(changes.tolist())
        fig.add_bar(
            x=[f"{year}년" for year in points], y=changes.round(1).tolist(), name=name,
            marker=dict(color=color, pattern=dict(shape=pattern, fgcolor="#FFFFFF", solidity=0.3)),
            text=[pct(value) for value in changes], textposition="outside", cliponaxis=False,
            textfont=dict(size=12, color=INK),
            hovertemplate="%{x} · %{y:+.1f}%<extra>%{fullData.name}</extra>",
        )
    span = max(values) - min(values)
    fig.update_layout(barmode="group", bargap=0.28, bargroupgap=0.06)
    fig.update_yaxes(title="전년 대비 변화율", ticksuffix="%", zeroline=True, zerolinewidth=2,
                     range=[min(values) - 0.18 * span, max(values) + 0.18 * span])
    fig.update_xaxes(showgrid=False)
    return style(fig, 360)


def yoy_result(points, totals):
    """결과 문장에 쓰는 계산. 소득이 늘어난 해와, 그중 고급 수입 브랜드 합계도 늘어난 해를 골라요."""
    brand_growth = 100 * totals.pct_change()
    income_up = [year for year in points if GNI_GROWTH.at[year] > 0]
    both_up = [year for year in income_up if brand_growth.at[year] > 0]
    against = [year for year in income_up if brand_growth.at[year] <= 0]
    return brand_growth, income_up, both_up, against


def yoy_summary(points, totals, noun="고급 수입차"):
    """제목 아래 결과 문장: (한 줄 결론, 근거 문장)을 돌려줘요. 화면의 막대 수치만으로 설명할 수 있어요."""
    if totals is None or not points:
        return None, None
    brand_growth, income_up, both_up, against = yoy_result(points, totals)
    if not income_up:
        return "선택 기간에는 1인당 실질 GNI가 늘어난 해가 없어요.", None
    headline = f"소득이 늘어난 {len(income_up)}개 해 중 {len(both_up)}개 해에 {noun} 등록도 늘었어요."
    details = []
    if both_up:
        details.append(f"함께 늘어난 해: {', '.join(f'{y}년' for y in both_up)}.")
    for year in against:
        details.append(f"{year}년은 소득이 {pct(GNI_GROWTH.at[year])} 늘었지만 {noun} 등록은 "
                       f"{pct(brand_growth.at[year])}, 전국 신규등록은 {pct(100 * MARKET.pct_change().at[year])}였어요.")
    return headline, " ".join(details) or None


# ③ 세그먼트별 변화 ─────────────────────────────────────────────────

def segment_change_chart(comparable, start, end):
    rows = []
    for group in GROUPS:
        brands = [brand for brand in comparable if BRAND_GROUP[brand] == group]
        if brands:
            before, after = int(COUNTS.loc[start, brands].sum()), int(COUNTS.loc[end, brands].sum())
            rows.append((group, before, after, GROUP_COLORS[group]))
    before = sum(row[1] for row in rows)
    after = sum(row[2] for row in rows)
    if len(rows) > 1:
        rows.append(("전체", before, after, "#6B7280"))

    labels = [row[0] for row in rows]
    changes = [100 * (row[2] / row[1] - 1) for row in rows]
    fig = go.Figure(go.Bar(
        orientation="h", y=labels, x=changes,
        marker=dict(color=[row[3] for row in rows],
                    pattern=dict(shape=[""] * (len(rows) - 1) + ["/"], fgcolor="#FFFFFF", solidity=0.3)),
        customdata=[[row[1], row[2]] for row in rows],
        hovertemplate=f"%{{y}}<br>{start}년 %{{customdata[0]:,}}대 → {end}년 %{{customdata[1]:,}}대"
                      "<br>%{x:+.1f}%<extra></extra>",
    ))
    # 수치는 0 기준선의 반대편에 적어 세그먼트 이름·화면 가장자리와 겹치지 않게 해요(좁은 화면 대응).
    for label, change, row in zip(labels, changes, rows):
        fig.add_annotation(
            x=0, y=label, xshift=-6 if change >= 0 else 6, xanchor="right" if change >= 0 else "left",
            text=f"<b>{pct(change)}</b><br>{signed_count(row[2] - row[1])}", showarrow=False,
            align="right" if change >= 0 else "left", font=dict(size=12, color=INK),
        )
    # 0 양쪽에 막대 반대편 수치가 들어갈 자리를 남기되, 한쪽으로만 큰 변화(전기차 등)는 그쪽으로 넓혀요.
    reach = max(abs(change) for change in changes)
    room = 0.3 * reach if reach > 100 and max(changes) > 3 * max(-min(changes), 0) else reach * 1.15
    fig.update_xaxes(title=f"{start}년 대비 {end}년 신규등록 변화율", ticksuffix="%",
                     range=[min(min(changes) * 1.15, -room), max(max(changes) * 1.15, room)], zeroline=True, zerolinewidth=2)
    fig.update_yaxes(autorange="reversed", automargin=True, showgrid=False)
    return style(fig, 70 + 52 * len(rows), legend=False)


# ④ 브랜드 ──────────────────────────────────────────────────────────

BRAND_YEARS = YEARS
BRAND_PATTERNS = {2021: "x", 2022: "-", 2023: "/", 2024: ".", 2025: ""}
BRAND_OPACITIES = {2021: 0.45, 2022: 0.50, 2023: 0.55, 2024: 0.75, 2025: 1.0}
BRAND_HOVER = (
    "<b>%{customdata[0]}</b><br>%{customdata[1]}년 · %{customdata[2]:,d}대"
    "<br>%{customdata[3]}<br>전년 대비 %{customdata[4]}<extra></extra>"
)
BRAND_HOVER_COLUMNS = ["브랜드", "연도", "신규등록대수", "세그먼트", "증감률"]


def load_brand_data():
    # 캐시하지 않아요: 데이터가 작고, 캐시하면 브랜드 구성을 바꿔 배포해도 이전 표가 남을 수 있어요.
    # 연도별 순위와 추이는 확인된 값만 표시해요.
    counts = COUNTS.loc[BRAND_YEARS]
    data = (
        counts.rename_axis("연도").reset_index()
        .melt(id_vars="연도", var_name="브랜드", value_name="신규등록대수")
        .sort_values(["브랜드", "연도"])
    )
    data["세그먼트"] = data["브랜드"].map(BRAND_GROUP)
    previous = data.groupby("브랜드")["신규등록대수"].shift()
    growth = 100 * (data["신규등록대수"] / previous.where(previous.gt(0)) - 1)
    data["증감률"] = growth.map(lambda value: pct(value) if pd.notna(value) else "–")
    return data


def legend_swatch(fig, name, color, pattern="", group=None):
    fig.add_bar(x=[None], y=[None], name=name, legendgroup=group,
                marker=dict(color=color, pattern=dict(shape=pattern, fgcolor="#FFFFFF", solidity=0.35)),
                hoverinfo="skip", showlegend=True)


def biggest_drop_year(shown):
    """선택한 브랜드 합계가 전년보다 가장 크게 줄어든 해(없으면 가장 최근 해)를 강조 기본값으로 써요."""
    complete = shown.pivot(index="연도", columns="브랜드", values="신규등록대수").dropna(axis=1)
    change = complete.sum(axis=1).diff().dropna()
    if change.empty:
        return BRAND_YEARS[-1]
    return int(change.idxmin()) if change.min() < 0 else BRAND_YEARS[-1]


def ranking_chart(shown, order, compare, x_max, highlight=None):
    fig = go.Figure()
    if compare:
        values = shown.pivot(index="브랜드", columns="연도", values="신규등록대수")
        for year in BRAND_YEARS:
            rows = shown[shown["연도"].eq(year)].dropna(subset=["신규등록대수"])
            if rows.empty:
                continue
            counts = rows["신규등록대수"].astype(int).tolist()
            labels = [f"’{year % 100} {value:,}대" for value in counts]
            label_colors, line_colors, line_widths = [INK] * len(rows), ["rgba(0,0,0,0)"] * len(rows), [0] * len(rows)
            opacity, label_size = BRAND_OPACITIES[year], 11
            if highlight is not None:
                if year == highlight:
                    # 강조한 해: 진하게, 전년보다 줄면 빨간 테두리·▼, 늘면 초록 테두리·▲
                    opacity, label_size = 1.0, 12
                    previous = values.get(year - 1)
                    for i, (brand, value) in enumerate(zip(rows["브랜드"], counts)):
                        before = previous.get(brand) if previous is not None else None
                        if before is None or pd.isna(before):
                            labels[i] = f"<b>{labels[i]}</b>"
                            continue
                        diff = value - int(before)
                        color = DOWN_COLOR if diff < 0 else UP_COLOR
                        arrow = "▼" if diff < 0 else "▲"
                        labels[i] = f"<b>{labels[i]}  {arrow}{abs(diff):,}</b>"
                        label_colors[i], line_colors[i], line_widths[i] = color, color, 2.5
                else:
                    # 나머지 해는 흐리게 둬서 강조한 해가 먼저 보이게 해요.
                    opacity, label_colors = 0.28, [MUTED] * len(rows)
            fig.add_bar(
                orientation="h", name=f"{year}년", showlegend=False,
                x=counts, y=rows["브랜드"].tolist(),
                marker=dict(color=rows["세그먼트"].map(GROUP_COLORS).tolist(), opacity=opacity,
                            line=dict(color=line_colors, width=line_widths),
                            pattern=dict(shape=BRAND_PATTERNS[year], fgcolor="#FFFFFF", solidity=0.35)),
                text=labels, textposition="outside", cliponaxis=False,
                textfont=dict(size=label_size, color=label_colors),
                customdata=rows[BRAND_HOVER_COLUMNS].to_numpy(), hovertemplate=BRAND_HOVER,
            )
        missing = shown[shown["신규등록대수"].isna()]
        for brand, year in missing[["브랜드", "연도"]].itertuples(index=False, name=None):
            status = status_label(brand, year)
            fig.add_annotation(x=0, y=brand, text=f"’{year % 100} {status}", showarrow=False,
                               xanchor="left", font=dict(size=11, color=MUTED), yshift=(len(BRAND_YEARS) // 2 - BRAND_YEARS.index(year)) * 14)
        for year in BRAND_YEARS:
            legend_swatch(fig, f"{year}년", "#6B7280", BRAND_PATTERNS[year])
        for group in shown["세그먼트"].unique():
            legend_swatch(fig, group, GROUP_COLORS[group])
        fig.update_layout(barmode="group", bargap=0.22, bargroupgap=0.04)
        height = len(order) * (22 * len(BRAND_YEARS)) + 110
    else:
        for group, color in GROUP_COLORS.items():
            rows = shown[shown["세그먼트"].eq(group)]
            if not rows.empty:
                fig.add_bar(
                    orientation="h", name=group, x=rows["신규등록대수"].astype(int).tolist(),
                    y=rows["브랜드"].tolist(), marker=dict(color=color),
                    text=[f"{value:,}대" for value in rows["신규등록대수"].astype(int)],
                    textposition="outside", cliponaxis=False, textfont=dict(size=12, color=INK),
                    customdata=rows[BRAND_HOVER_COLUMNS].to_numpy(), hovertemplate=BRAND_HOVER,
                )
        fig.update_layout(barmode="overlay", bargap=0.3)
        height = max(320, len(order) * 34 + 100)
    fig.update_yaxes(categoryorder="array", categoryarray=order, autorange="reversed",
                     automargin=True, showgrid=False, tickfont=dict(size=13))
    fig.update_xaxes(title="신규등록대수(대)", range=[0, x_max * (1.38 if compare else 1.22)],
                     fixedrange=True, tickformat="~s", nticks=5, tickangle=0)
    return style(fig, height)


def share_chart(filtered):
    """세그먼트 비중: 프리미엄이 90% 이상이라 도넛에서는 작은 조각이 안 보여 100% 누적 막대로 바꿨어요."""
    totals = (filtered.dropna(subset=["신규등록대수"])
              .groupby(["연도", "세그먼트"])["신규등록대수"].sum().unstack()
              .reindex(index=BRAND_YEARS, columns=list(GROUP_COLORS)).astype(float))
    totals = totals.loc[:, totals.sum().gt(0)]
    annual_totals = totals.sum(axis=1, min_count=1)
    shares = 100 * totals.div(annual_totals, axis=0)
    years = [f"{year}년" for year in shares.index]
    fig = go.Figure()
    for group in shares.columns:
        values = shares[group]
        fig.add_bar(
            orientation="h", name=group, y=years, x=[round(value, 2) if pd.notna(value) else None for value in values],
            marker=dict(color=GROUP_COLORS[group]),
            text=[f"{value:.1f}%" if value >= 20 else "" for value in values],
            textposition="inside", insidetextanchor="middle", textfont=dict(color="#FFFFFF", size=12),
            customdata=[int(value) if pd.notna(value) else None for value in totals[group]],
            hovertemplate="%{y} · " + group + "<br>%{x:.1f}% · %{customdata:,}대<extra></extra>",
        )
    # 작은 조각은 막대 오른쪽에 수치로 적어 줘요. 줄 수가 많으면 차트를 키워 연도끼리 겹치지 않게 해요.
    lines = 1 + max(sum(0 < value < 20 for value in row) for _, row in shares.iterrows())
    for year_label, (_, row) in zip(years, shares.iterrows()):
        small = [f"{group} {value:.1f}%" for group, value in row.items() if 0 < value < 20]
        total = annual_totals.at[int(year_label[:4])]
        summary = f"합계 {int(total):,}대" if pd.notna(total) else "등록대수 미확인"
        fig.add_annotation(x=1.01, xref="paper", y=year_label, xanchor="left", showarrow=False, align="left",
                           text=("<br>".join(small) + "<br>" if small else "") + f"<span style='color:{MUTED}'>{summary}</span>",
                           font=dict(size=12, color=INK))
    fig.update_layout(barmode="stack", bargap=0.35)
    fig.update_xaxes(range=[0, 100], ticksuffix="%", title="세그먼트 비중", fixedrange=True)
    fig.update_yaxes(autorange="reversed", showgrid=False)
    fig = style(fig, 340 if lines <= 3 else 110 + len(years) * (17 * lines + 22))
    fig.update_layout(margin=dict(r=150), legend=dict(traceorder="normal"))
    return fig


# 같은 세그먼트 안에서는 명도(진함→연함)와 마커 모양으로 브랜드를 구분해요. 색상(파랑·주황·보라)은 세그먼트 뜻 그대로예요.
SEGMENT_SHADES = {
    # 순위가 붙어 있는 브랜드(3·4위 등)는 명도가 크게 다르도록 진함·중간·연함·아주 진함 순으로 배정해요.
    "프리미엄": ["#163E73", "#3A78C2", "#7AA7DE", "#0A2342", "#5584C4"],
    "럭셔리": ["#8A4510", "#E07B28", "#5C2D08", "#F0A766"],
    "플래그십·슈퍼카": ["#432778", "#8E68D4", "#2A1650", "#B9A1E6"],
    "전기차": ["#8A1F5E", "#D86AAE", "#C2418F"],
}
TREND_SYMBOLS = ["circle", "square", "diamond", "triangle-up", "triangle-down", "star", "hexagon", "x"]
TREND_HEIGHT, TREND_MARGIN = 440, dict(l=8, r=118, t=16, b=36)
LOG_TICKS = [100, 200, 500, 1000, 2000, 5000, 10000, 20000, 50000, 100000]
# 범위가 좁을 때(한 자릿수 배 이내) 쓰는 촘촘한 눈금이에요.
LOG_TICKS_FINE = [100, 150, 200, 300, 500, 700, 1000, 1500, 2000, 3000, 5000, 7000,
                  10000, 15000, 20000, 30000, 50000, 70000, 100000]


def brand_rank(data):
    """2025년 등록대수 순위(없으면 마지막 확인값). 색·마커 배정과 기본 상위 4개 선택에 함께 써요."""
    latest = (data.dropna(subset=["신규등록대수"]).sort_values("연도")
              .groupby("브랜드")["신규등록대수"].last())
    in_2025 = data[data["연도"].eq(2025)].set_index("브랜드")["신규등록대수"]
    return in_2025.fillna(latest).fillna(0).sort_values(ascending=False, kind="stable")


def brand_styles(data):
    rank = brand_rank(data)
    styles = {}
    for group in GROUP_COLORS:
        members = [brand for brand in rank.index if BRAND_GROUP[brand] == group]
        for index, brand in enumerate(members):
            shades = SEGMENT_SHADES[group]
            styles[brand] = (shades[index % len(shades)], TREND_SYMBOLS[index % len(TREND_SYMBOLS)])
    return styles


def spread_labels(positions, gap):
    """라벨 y 위치(0–1)를 최소 간격만큼 벌려요. 점 위치는 그대로 두고 라벨만 움직여요."""
    order = sorted(range(len(positions)), key=lambda i: positions[i])
    placed = [positions[i] for i in order]
    for i in range(1, len(placed)):
        placed[i] = max(placed[i], placed[i - 1] + gap)
    if placed and placed[-1] > 1:
        placed[-1] = 1
        for i in range(len(placed) - 2, -1, -1):
            placed[i] = min(placed[i], placed[i + 1] - gap)
    result = [0.0] * len(positions)
    for slot, i in enumerate(order):
        result[i] = placed[slot]
    return result


def brand_trend_chart(rows, styles, log_scale):
    fig = go.Figure()
    observed = rows.dropna(subset=["신규등록대수"])
    low, high = float(observed["신규등록대수"].min()), float(observed["신규등록대수"].max())
    if log_scale:
        y_range = [math.log10(low * 0.75), math.log10(high * 1.3)]
        to_fraction = lambda value: (math.log10(value) - y_range[0]) / (y_range[1] - y_range[0])
    else:
        y_range = [0, high * 1.1]
        to_fraction = lambda value: value / y_range[1]

    labels = []
    for brand, brand_rows in rows.groupby("브랜드", sort=False):
        brand_rows = brand_rows.sort_values("연도")
        color, symbol = styles[brand]
        values = brand_rows["신규등록대수"]
        fig.add_scatter(
            name=brand, x=brand_rows["연도"].tolist(),
            y=[int(value) if pd.notna(value) else None for value in values],
            mode="lines+markers", connectgaps=False, showlegend=False,
            line=dict(color=color, width=2.5), marker=dict(symbol=symbol, size=9, color=color,
                                                          line=dict(color="#FFFFFF", width=1)),
            customdata=[tuple(None if pd.isna(value) else value for value in row)
                        for row in brand_rows[BRAND_HOVER_COLUMNS].itertuples(index=False, name=None)],
            hovertemplate=[
                BRAND_HOVER.replace("<extra>", f"<br>{year}년 국내 출시<extra>") if year == LAUNCH[brand] else BRAND_HOVER
                for year in brand_rows["연도"]
            ] if brand in LAUNCH else BRAND_HOVER,
        )
        last = brand_rows.dropna(subset=["신규등록대수"]).iloc[-1]
        labels.append((brand, int(last["연도"]), to_fraction(float(last["신규등록대수"])), color))

    plot_height = TREND_HEIGHT - TREND_MARGIN["t"] - TREND_MARGIN["b"]
    spread = spread_labels([label[2] for label in labels], gap=17 / plot_height)
    for (brand, year, _, color), y in zip(labels, spread):
        fig.add_annotation(x=year, xref="x", y=y, yref="paper", text=f"<b>{brand}</b>", showarrow=False,
                           xanchor="left", xshift=9, font=dict(color=color, size=12))

    fig.update_xaxes(tickvals=BRAND_YEARS, ticktext=[f"{year}년" for year in BRAND_YEARS],
                     range=[BRAND_YEARS[0] - 0.12, BRAND_YEARS[-1] + 0.06], showgrid=False, fixedrange=True)
    if log_scale:
        in_range = lambda ticks: [tick for tick in ticks if y_range[0] <= math.log10(tick) <= y_range[1]]
        ticks = in_range(LOG_TICKS_FINE)
        if len(ticks) > 7:
            ticks = in_range(LOG_TICKS)
        fig.update_yaxes(type="log", range=y_range, tickvals=ticks, ticktext=[f"{tick:,}대" for tick in ticks])
    else:
        fig.update_yaxes(range=y_range, tickformat=",d", ticksuffix="대", nticks=6)
    fig.update_yaxes(title=None, gridcolor="#F1F2F4", zeroline=False, fixedrange=True,
                     tickfont=dict(color=MUTED, size=11))
    fig = style(fig, TREND_HEIGHT, legend=False)
    fig.update_layout(hovermode="closest", margin=TREND_MARGIN)
    return fig


def show_brand_trends(filtered, groups, picked):
    data = load_brand_data()
    styles = brand_styles(data)
    rank = brand_rank(data)
    compare_label = f"필터에서 고른 브랜드 ({len(picked)}개)"
    modes = [group for group in GROUP_COLORS if group in groups and filtered["세그먼트"].eq(group).any()]
    if picked:
        # 왼쪽 필터에서 브랜드를 고르면 그 브랜드끼리의 비교를 맨 앞(기본)으로 보여 줘요.
        modes.insert(0, compare_label)
    mode_col, log_col = st.columns([4, 1], vertical_alignment="bottom")
    mode = mode_col.radio("보기", modes, horizontal=True, key="trend_mode",
                          help="다른 세그먼트 브랜드끼리 비교하려면 왼쪽 필터의 ‘브랜드 좁히기’에서 고르세요.")
    log_scale = log_col.toggle("로그 축", help="수만 대와 수백 대 브랜드의 변화율을 같은 기울기로 비교할 때 켜세요.")

    if mode == compare_label:
        options = [brand for brand in rank.index if brand in picked and brand in set(filtered["브랜드"])]
        default = options
    else:
        options = [brand for brand in rank.index if BRAND_GROUP[brand] == mode and brand in set(filtered["브랜드"])]
        default = options[:4]
    chosen = st.multiselect("표시할 브랜드 (추가·제거)", options, default=default, key=f"trend_brands_{mode}",
                            placeholder="브랜드를 하나 이상 고르세요")
    if not chosen:
        st.info("표시할 브랜드를 하나 이상 골라 주세요.")
        return

    if mode == compare_label:
        title = f"필터 브랜드 비교 · {', '.join(chosen)}"
    elif chosen == default:
        title = f"{mode} · 2025년 등록 상위 {len(chosen)}개 브랜드"
    else:
        title = f"{mode} · 선택한 {len(chosen)}개 브랜드"
    st.markdown(f"**{title}** — 신규등록대수 추이, 2021–2025년" + (" (로그 축)" if log_scale else ""))
    single = [brand for brand in chosen
              if filtered[filtered["브랜드"].eq(brand)]["신규등록대수"].notna().sum() == 1]
    basis("KAIDA 수입 승용차 · 점은 실제 관측값, 끊긴 곳은 미확인" +
          (f" · {', '.join(single)}는 확인된 해가 하나라 점만 표시" if single else ""))
    rows = filtered[filtered["브랜드"].isin(chosen)]
    show(brand_trend_chart(rows, styles, log_scale), "imports_brand_trends")


def show_brand_explorer(groups, brand_filter, picked):
    data = load_brand_data()
    filtered = data[data["세그먼트"].isin(groups) & data["브랜드"].isin(brand_filter)]
    if filtered.empty:
        st.info("왼쪽 필터에서 고른 브랜드 중 2021–2025년 비교 대상이 없어요.")
        return

    ranking_tab, share_tab, trend_tab = st.tabs(["순위·연도 비교", "세그먼트 비중", "브랜드별 추이"])
    with ranking_tab:
        year_col, toggle_col = st.columns([3, 1], vertical_alignment="bottom")
        compare_label = "5개년 비교"
        year = year_col.radio(
            "등록 연도 · 이 순위 차트에만 적용", [*BRAND_YEARS, compare_label], index=len(BRAND_YEARS) - 1, horizontal=True,
            format_func=lambda value: f"{value}년" if isinstance(value, int) else value,
        )
        show_all = toggle_col.toggle("전체 브랜드 보기", help="끄면 상위 10개만 보여 줘요.")
        compare = year == compare_label
        period = filtered if compare else filtered[filtered["연도"].eq(year)]
        unlaunched = [brand for brand in brand_filter if not compare and status_label(brand, year) == "미출시"]
        if unlaunched:
            st.caption(" · ".join(f"{brand} {year}년 미출시 ({LAUNCH[brand]}년 국내 출시)" for brand in unlaunched))
        available = period.dropna(subset=["신규등록대수"])
        if available.empty:
            st.info("선택한 조건에서 확인된 등록대수가 없어요.")
        else:
            ranking = available.groupby("브랜드")["신규등록대수"].sum().sort_values(ascending=False, kind="stable")
            order = (ranking if show_all else ranking.head(10)).index.tolist()
            shown = period[period["브랜드"].isin(order)]
            scope = "상위 10개" if not show_all and len(ranking) > 10 else f"{len(order)}개 전체"
            highlight = None
            if compare:
                # 5개년 막대는 무늬만으로 구분이 어려워서, 한 해를 골라 전년 대비 증감을 색으로 드러내요.
                options = ["강조 안 함", *BRAND_YEARS[1:]]
                default = biggest_drop_year(shown)
                picked_year = st.segmented_control(
                    "전년 대비 강조", options, default=default, key="brand_highlight",
                    format_func=lambda value: f"{value}년" if isinstance(value, int) else value,
                    help="고른 해의 막대만 진하게 보여 주고, 전년보다 줄면 빨간 테두리·▼, 늘면 초록 테두리·▲로 표시해요. "
                         "기본값은 합계가 가장 크게 줄어든 해예요.")
                highlight = picked_year if isinstance(picked_year, int) else None
            basis(("2021–2025년 · 5개년 확인분 합계 순으로 정렬 · 연도는 막대 무늬와 레이블로 구분"
                   + (f" · {highlight}년 강조: 빨간 테두리 = 전년보다 감소" if highlight else "")
                   if compare else f"{year}년") + f" · 브랜드 {scope} · KAIDA 수입 승용차")
            missing = shown.loc[shown["신규등록대수"].isna(), ["브랜드", "연도"]]
            not_launched = [status_label(brand, y) == "미출시" for brand, y in missing.itertuples(index=False, name=None)]
            if any(not_launched):
                launched = sorted({brand for brand, flag in zip(missing["브랜드"], not_launched) if flag},
                                  key=lambda brand: LAUNCH[brand])
                st.caption("미출시(빈 칸) · " + ", ".join(f"{brand} {LAUNCH[brand]}년 국내 출시" for brand in launched))
                missing = missing.loc[[not flag for flag in not_launched]]
            if not missing.empty:
                st.caption("등록대수 미확인(빈 칸) · " + ", ".join(
                    f"{brand} {missing_year}년" for brand, missing_year in missing.itertuples(index=False, name=None)))
            show(ranking_chart(shown, order, compare, float(data["신규등록대수"].max()), highlight), "imports_brands")

    with share_tab:
        basis("2021–2025년 · 왼쪽 필터의 브랜드 중 확인된 등록대수 합계 · 20% 미만 조각은 막대 오른쪽에 수치로 표시")
        show(share_chart(filtered), "imports_share")
        footnote("연도별 확인된 브랜드 기준이라 ①~③과 집계 대상이 다를 수 있음")

    with trend_tab:
        show_brand_trends(filtered, groups, picked)


# 화면 ──────────────────────────────────────────────────────────────

def sidebar_filters():
    """왼쪽 사이드바의 필터. 위젯 key로 값을 세션에 두어, 사이드바를 닫았다 열어도 선택이 유지돼요."""
    with st.sidebar:
        st.header("필터")
        st.caption("‘고급 수입차’ 탭에 선택 즉시 적용돼요. 기간은 차트 ①②③에, 세그먼트·브랜드는 상단 지표와 차트 ①–④에 적용돼요. "
                   "‘전기차 비교’ 탭은 2021–2025년 전체를 보여 줘요.")
        start, end = st.select_slider("비교 기간 (①②③)", options=YEARS, value=(YEARS[0], YEARS[-1]),
                                      format_func=lambda year: f"{year}년", key="filter_period")
        groups = st.multiselect("세그먼트 (①–④)", LUXURY_GROUPS, default=LUXURY_GROUPS, key="filter_groups")
        options = [brand for group in groups for brand in GROUPS[group]]
        # 세그먼트를 바꿔 목록에서 빠진 브랜드만 지우고, 여전히 고를 수 있는 브랜드는 그대로 둬요.
        # 값을 바꿀 필요가 있을 때만 써야, 막 고른 선택을 서버 값이 덮어쓰지 않아요.
        current = st.session_state.get("filter_brands", [])
        kept = [brand for brand in current if brand in options]
        if kept != current:
            st.session_state["filter_brands"] = kept
        picked = st.multiselect("브랜드 좁히기 (①–④)", options, key="filter_brands",
                                placeholder="비워 두면 선택한 세그먼트의 모든 브랜드")
    return start, end, groups, options, picked


def filter_summary(start, end, groups, picked):
    period = f"{start}–{end}년" if start != end else f"{start}년"
    segments = "전체 세그먼트" if set(groups) == set(LUXURY_GROUPS) else (", ".join(groups) or "세그먼트 없음")
    if not picked:
        brands = "전체 브랜드"
    elif len(picked) <= 3:
        brands = ", ".join(picked)
    else:
        brands = f"{', '.join(picked[:3])} 외 {len(picked) - 3}개"
    return f"{period} · {segments} · {brands}"


PAGE_CSS = f"""<style>
/* 상단 여백을 줄여 첫 그래프가 노트북·강의실 화면에서 더 일찍 보이게 해요. */
[data-testid="stHeader"] {{ background: transparent; }}
[data-testid="stMainBlockContainer"] {{ padding-top: 2.6rem; padding-bottom: 3rem; max-width: 1240px; }}
h1 {{ font-size: 2.1rem !important; font-weight: 800 !important; padding: 0 0 .15rem !important; color: {INK}; }}
h3 {{ font-size: 1.3rem !important; font-weight: 700 !important; color: {INK}; padding-bottom: .1rem !important; }}
hr {{ margin: 1.6rem 0 1rem !important; border-color: {LINE} !important; }}
[data-testid="stCaptionContainer"] {{ color: {MUTED}; }}
/* 차트는 흰 카드 위에 놓아요. */
[data-testid="stPlotlyChart"] {{ background: #FFFFFF; border: 1px solid {LINE}; border-radius: 10px; padding: 10px 8px 4px; }}
/* 좁은 사이드바에서 슬라이더 양 끝의 연도 라벨이 잘리지 않도록 좌우 여백을 줘요. */
[data-testid="stSidebar"] [data-testid="stSlider"] [data-baseweb="slider"] {{ padding: 0 18px; }}
.subtitle {{ font-size: 1.15rem; font-weight: 600; color: {INK}; margin: 0 0 .55rem; }}
.filter-line {{ display: flex; flex-wrap: wrap; gap: .35rem .6rem; align-items: center; margin-bottom: .8rem; font-size: .9rem; }}
.filter-chip {{ background: #FFFFFF; border: 1px solid {LINE}; border-radius: 999px; padding: .15rem .7rem; color: {INK}; font-weight: 600; }}
.filter-hint {{ color: {MUTED}; font-size: .82rem; }}
.result {{ background: #FFFFFF; border: 1px solid {LINE}; border-left: 4px solid #3B6EA8; border-radius: 10px;
          padding: .7rem 1rem; margin-bottom: .9rem; }}
.result strong {{ display: block; font-size: 1.08rem; color: {INK}; }}
.result span {{ display: block; margin-top: .2rem; color: {MUTED}; font-size: .9rem; }}
.result .limit {{ margin-top: .45rem; padding-top: .4rem; border-top: 1px dashed {LINE}; font-size: .84rem; }}
.result .limit b {{ color: #B3261E; font-weight: 700; }}
.ev-note {{ background: #FFFFFF; border: 1px solid {LINE}; border-left: 4px solid #C2418F; border-radius: 10px;
  padding: .7rem 1rem; margin: .2rem 0 .6rem; word-break: keep-all; }}
.ev-note strong {{ display: block; font-size: .98rem; color: {INK}; }}
.ev-note span {{ display: block; margin-top: .2rem; color: {MUTED}; font-size: .9rem; line-height: 1.55; }}
.ev-note b {{ color: {INK}; }}
.kpi-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: .8rem; margin-bottom: .2rem; }}
.kpi {{ background: #FFFFFF; border: 1px solid {LINE}; border-radius: 10px; padding: .75rem 1rem;
       display: flex; flex-direction: column; gap: .15rem; }}
.kpi-label {{ font-size: .88rem; font-weight: 600; color: {INK}; }}
.kpi-scope {{ font-size: .78rem; color: {MUTED}; }}
.kpi-value {{ font-size: 1.85rem; font-weight: 700; color: {INK}; line-height: 1.2; margin-top: .15rem; white-space: nowrap; }}
.kpi-value small {{ font-size: 1rem; font-weight: 600; margin-left: .15rem; }}
.kpi-delta {{ font-size: .86rem; color: {MUTED}; margin-top: auto; }}
.kpi-delta b {{ font-weight: 700; }}
.kpi-delta .up {{ color: {UP_COLOR}; }}
.kpi-delta .down {{ color: {DOWN_COLOR}; }}
.footnote {{ color: {MUTED}; font-size: .8rem; margin: .35rem 0 0; }}
/* 차트 등장 애니메이션: 선은 왼쪽에서 오른쪽으로 그려지고, 막대는 차례로 떠오르고,
   선 끝 숫자·라벨은 그다음에 나타나요. 차트가 새로 그려질 때(처음 열 때, 필터로 데이터가 바뀔 때) 재생돼요. */
@keyframes chart-wipe {{ from {{ clip-path: inset(-30px 100% -30px -30px); }} to {{ clip-path: inset(-30px -30px -30px -30px); }} }}
@keyframes chart-rise {{ from {{ opacity: 0; transform: translateY(10px); }} to {{ opacity: 1; transform: none; }} }}
@keyframes chart-fade {{ from {{ opacity: 0; }} to {{ opacity: 1; }} }}
[data-testid="stPlotlyChart"] .scatterlayer {{ animation: chart-wipe 1.1s cubic-bezier(.33, 0, .2, 1) both; }}
[data-testid="stPlotlyChart"] .barlayer .point {{ animation: chart-rise .55s cubic-bezier(.2, .7, .3, 1) both; }}
[data-testid="stPlotlyChart"] .barlayer .point:nth-child(2) {{ animation-delay: .07s; }}
[data-testid="stPlotlyChart"] .barlayer .point:nth-child(3) {{ animation-delay: .14s; }}
[data-testid="stPlotlyChart"] .barlayer .point:nth-child(4) {{ animation-delay: .21s; }}
[data-testid="stPlotlyChart"] .barlayer .point:nth-child(5) {{ animation-delay: .28s; }}
[data-testid="stPlotlyChart"] .barlayer .point:nth-child(6) {{ animation-delay: .35s; }}
[data-testid="stPlotlyChart"] .barlayer .point:nth-child(n+7) {{ animation-delay: .42s; }}
[data-testid="stPlotlyChart"] .infolayer .annotation {{ animation: chart-fade .45s ease-out .75s both; }}
/* 움직임 줄이기를 켠 사용자에게는 애니메이션 없이 바로 보여 줘요. */
@media (prefers-reduced-motion: reduce) {{
  [data-testid="stPlotlyChart"] .scatterlayer,
  [data-testid="stPlotlyChart"] .barlayer .point,
  [data-testid="stPlotlyChart"] .infolayer .annotation {{ animation: none !important; }}
}}
/* 한글이 단어 중간에서 줄바꿈되지 않게 해요. */
h1, h3, .subtitle, .result, .kpi-label, .kpi-scope, .filter-chip {{ word-break: keep-all; }}
/* 좁은 화면: 상단 버튼 줄과 겹치지 않게 여백을 두고, 제목과 카드를 조금 줄여요. */
@media (max-width: 640px) {{
  [data-testid="stMainBlockContainer"] {{ padding-top: 3.4rem; }}
  h1 {{ font-size: 1.65rem !important; }}
  .subtitle {{ font-size: 1rem; }}
  .kpi {{ padding: .6rem .85rem; }}
  .kpi-value {{ font-size: 1.6rem; }}
}}
</style>"""


# ②~④ 스크롤 진입 애니메이션 ──────────────────────────────────────────
# ①은 위 PAGE_CSS의 등장 애니메이션을 그대로 쓰고, ②~④는 차트가 화면에 들어올 때 한 번만 재생해요.
# 같은 그림은 다시 보여도 반복하지 않고, 필터로 그림이 바뀌면(show()가 새 키로 다시 그림) 새 차트로 한 번 재생해요.
# 숨겨진 탭의 차트는 크기가 0이라 화면에 들어온 것으로 치지 않아요.
REVEAL_KINDS = {
    "imports_yoy": "grow-v",          # ② 세로 막대: 0% 기준선에서 위·아래로
    "imports_segments": "grow-h",     # ③ 가로 막대: 0% 기준선에서 오른쪽·왼쪽으로
    "imports_brands": "grow-h",       # ④ 순위: 0에서 오른쪽으로
    "imports_share": "wipe",          # ④ 비중: 누적 막대를 왼쪽에서 오른쪽으로 펼침
    "imports_brand_trends": "line",   # ④ 추이: 오래된 연도에서 최신 연도로 선을 그림
    "ev_trend": "line",               # 전기차 탭 추이
    "ev_yoy": "grow-v",               # 전기차 탭 전년 대비
    "ev_brands": "grow-h",            # 전기차 탭 브랜드별 5개년
    # 통합 대시보드(unified_page.py): 막대는 0에서 자라나고, 선·점은 왼쪽에서 오른쪽으로 그려진다.
    "u_yoy": "grow-v",
    "u_long": "grow-v",
    "u_scatter": "line",
    "u_rank": "grow-h",
    "u_ev_brands": "grow-h",
    "u_ev_models": "grow-h",
    "u_ev_pair": "grow-h",
    "u_ev_monthly": "line",
}
_REVEAL_BOXES = [f".st-key-chartbox_{key}" for key in REVEAL_KINDS]
_REVEAL_LABELS = ":is(.bartext, .textpoint, .infolayer .annotation)"
REVEAL_CSS = "<style>\n" + "\n".join([
    # 전역 등장 애니메이션(①용)은 ②~④에서 끄고, 아래 스크립트가 대신 재생해요.
    f"{box} [data-testid='stPlotlyChart'] :is(.scatterlayer, .barlayer .point, .infolayer .annotation) "
    "{ animation: none !important; }" for box in _REVEAL_BOXES
] + [
    # 스크립트가 준비된 경우(html.rv-armed)에만 재생 전 데이터·값 라벨을 숨겨요. 축·범례는 처음부터 보여요.
    f"html.rv-armed {box} .js-plotly-plot:not(.rv-play) :is(.barlayer, .scatterlayer) {{ visibility: hidden; }}"
    for box in _REVEAL_BOXES
] + [
    f"html.rv-armed {box} .js-plotly-plot {_REVEAL_LABELS} {{ transition: opacity .25s ease-out; }}\n"
    # Plotly가 주석에 인라인 opacity를 넣어서 !important로 덮어써요.
    f"html.rv-armed {box} .js-plotly-plot:not(.rv-done) {_REVEAL_LABELS} {{ opacity: 0 !important; }}"
    for box in _REVEAL_BOXES
] + [
    # 상단 카드 숫자 슬롯 릴: 원래 숫자 위에 같은 글자 폭으로 겹쳐요.
    ".kpi-num { display: inline-block; position: relative; }",
    ".kpi-num.slot-on { -webkit-text-fill-color: transparent; }",
    ".slot-reels { position: absolute; left: 0; top: 0; white-space: nowrap; -webkit-text-fill-color: currentColor; }",
    ".slot-col { display: inline-block; position: relative; }",
    # 잘라 보이는 창은 절대 위치라 기준선에 영향이 없어요(애니메이션 중에도 확실히 잘리도록 overflow 사용).
    ".slot-window { position: absolute; inset: 0; overflow: hidden; "
    "-webkit-mask-image: linear-gradient(transparent, #000 22%, #000 78%, transparent); "
    "mask-image: linear-gradient(transparent, #000 22%, #000 78%, transparent); }",
    ".slot-ghost { visibility: hidden; }",
    ".slot-strip { position: absolute; left: 0; right: 0; top: 0; text-align: center; will-change: transform; }",
    ".slot-strip > span { display: block; }",
]) + "\n</style>"

_REVEAL_SCRIPT = """
(function () {
  if (window.__rvInstalled) return;
  window.__rvInstalled = true;
  // 동작 줄이기를 켠 경우: 숨기지도 재생하지도 않고 결과를 바로 보여요.
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  // 앱이 새 버전으로 바뀌어도 열린 페이지가 새 차트 목록을 쓰도록, 목록은 매 실행마다 갱신되는 전역에서 읽어요.
  if (!window.__rvKinds) window.__rvKinds = __KINDS__;
  var DUR = 650, EASE = 'cubic-bezier(.2,.7,.3,1)';
  var played = new WeakSet(), watched = new WeakSet(), inView = new WeakSet();
  document.documentElement.classList.add('rv-armed');

  function kindOf(plot) {
    var kinds = window.__rvKinds || {};
    for (var key in kinds) { if (plot.closest('.st-key-chartbox_' + key)) return kinds[key]; }
    return null;
  }
  // Plotly 막대 경로는 방향과 상관없이 "M x0,y0 V y1 H x1 ..." 형식이에요.
  // 세로 막대는 y0, 가로 막대는 x0이 기준선(0%)이라, 그쪽을 축으로 늘려요.
  function growFrom(path, vertical) {
    var m = /^M([\\d.e+-]+),([\\d.e+-]+)V([\\d.e+-]+)H([\\d.e+-]+)/.exec(path.getAttribute('d') || '');
    if (!m) return null;
    var base = vertical ? +m[2] : +m[1], end = vertical ? +m[3] : +m[4];
    if (Math.abs(end - base) < 0.5) return null;
    if (vertical) return { from: 'scaleY(0)', origin: end < base ? '50% 100%' : '50% 0%' };
    return { from: 'scaleX(0)', origin: end > base ? '0% 50%' : '100% 50%' };
  }
  function play(plot) {
    if (played.has(plot) || !inView.has(plot) || !plot.querySelector('.main-svg')) return;
    var box = plot.getBoundingClientRect();
    if (box.width < 2 || box.height < 2) return;
    played.add(plot);
    var kind = kindOf(plot);
    plot.classList.add('rv-play');
    if (kind === 'grow-v' || kind === 'grow-h') {
      plot.querySelectorAll('.barlayer .trace').forEach(function (trace) {
        trace.querySelectorAll('.point path').forEach(function (path, i) {
          var g = growFrom(path, kind === 'grow-v');
          if (!g) return;
          path.style.transformBox = 'fill-box';
          path.style.transformOrigin = g.origin;
          path.animate([{ transform: g.from }, { transform: 'none' }],
                       { duration: DUR, easing: EASE, delay: Math.min(i, 6) * 30, fill: 'backwards' });
        });
      });
    } else {
      var layer = kind === 'line' ? '.scatterlayer' : '.barlayer';
      plot.querySelectorAll(layer).forEach(function (el) {
        el.animate([{ clipPath: 'inset(-30px 100% -30px -30px)' }, { clipPath: 'inset(-30px -30px -30px -30px)' }],
                   { duration: kind === 'line' ? DUR + 150 : DUR, easing: EASE });
      });
    }
    setTimeout(function () { plot.classList.add('rv-done'); }, (kind === 'line' ? DUR + 150 : DUR + 180));
  }
  var io = new IntersectionObserver(function (entries) {
    entries.forEach(function (e) {
      if (e.isIntersecting && e.intersectionRect.height > 0) { inView.add(e.target); play(e.target); }
      else inView.delete(e.target);
    });
  }, { rootMargin: '0px 0px -12% 0px', threshold: 0 });
  // ── 상단 카드 숫자: 슬롯머신 릴 ─────────────────────────────────────
  // 원래 숫자(React가 관리)는 그대로 두고 투명하게만 만든 뒤, 그 위에 릴을 겹쳐 굴리고 끝나면 치워요.
  // 카드별로 마지막 값을 기억해서, 처음 볼 때와 값이 바뀔 때만 굴려요.
  var lastValue = {}, pending = new WeakSet(), kpiSeen = new WeakSet();
  var kpiIO = new IntersectionObserver(function (entries) {
    entries.forEach(function (e) {
      if (e.isIntersecting && pending.has(e.target)) { pending.delete(e.target); spin(e.target); }
    });
  }, { threshold: 0.6 });
  function slotKey(el) {
    var card = el.closest('.kpi'), label = card && card.querySelector('.kpi-label');
    return (label ? label.textContent : '?') + (el.closest('.kpi-delta') ? '|delta' : '|value');
  }
  function inViewport(el) {
    var r = el.getBoundingClientRect();
    return r.width > 0 && r.bottom > 0 && r.top < window.innerHeight;
  }
  function spin(el) {
    var text = el.dataset.v || '';
    if (el.__slot) { el.__slot.remove(); el.__slot = null; }
    var reel = document.createElement('span');
    reel.className = 'slot-reels';
    reel.setAttribute('aria-hidden', 'true');
    var cols = [];
    for (var i = 0; i < text.length; i++) {
      var ch = text[i];
      var col = document.createElement('span');
      if (!/[0-9]/.test(ch)) { col.className = 'slot-char'; col.textContent = ch; reel.appendChild(col); continue; }
      col.className = 'slot-col';
      var ghost = document.createElement('span');   // 너비와 기준선을 원래 글자와 똑같이 맞추는 자리 표시
      ghost.className = 'slot-ghost'; ghost.textContent = ch;
      var strip = document.createElement('span');
      strip.className = 'slot-strip';
      var d = +ch, steps = 12 + cols.length * 3;     // 뒤쪽 자리일수록 더 오래 돌아 순서대로 멈춰요
      // 맨 위는 목표+1(살짝 넘쳤다 돌아올 때 보이는 숫자), 그다음 목표, 그 아래로 역순 숫자
      for (var k = -1; k <= steps; k++) {
        var s = document.createElement('span');
        s.textContent = String(((d - k) % 10 + 10) % 10);
        strip.appendChild(s);
      }
      var win = document.createElement('span');     // 한 칸만 보이게 자르는 창
      win.className = 'slot-window';
      win.appendChild(strip);
      col.appendChild(ghost); col.appendChild(win); reel.appendChild(col);
      cols.push({ strip: strip, steps: steps, col: col });
    }
    el.appendChild(reel);
    el.__slot = reel;
    el.classList.add('slot-on');
    var longest = 0;
    cols.forEach(function (c, idx) {
      var h = c.col.getBoundingClientRect().height;
      var dur = 800 + idx * 100;               // 첫 자리 0.8초, 자리마다 0.1초씩 늦게 멈춤
      longest = Math.max(longest, dur);
      c.strip.animate(
        [{ transform: 'translateY(' + (-(c.steps + 1) * h) + 'px)' }, { transform: 'translateY(' + (-h) + 'px)' }],
        { duration: dur, easing: 'cubic-bezier(.3,.6,.2,1.04)', fill: 'both' });
    });
    setTimeout(function () {
      if (el.__slot === reel) { reel.remove(); el.__slot = null; el.classList.remove('slot-on'); }
    }, longest + 60);
  }
  function scanKpi() {
    document.querySelectorAll('.kpi-num').forEach(function (el) {
      var key = slotKey(el), v = el.dataset.v;
      if (lastValue[key] === v && kpiSeen.has(el)) return;
      var changed = lastValue[key] !== v;
      lastValue[key] = v;
      kpiSeen.add(el);
      if (!changed) return;                       // 같은 값을 다시 그린 것뿐이면 굴리지 않아요
      if (inViewport(el)) spin(el);
      else { pending.add(el); kpiIO.observe(el); } // 화면 밖이면 보일 때까지 기다려요
    });
  }
  function scan() {
    document.querySelectorAll('.js-plotly-plot').forEach(function (plot) {
      if (!watched.has(plot) && kindOf(plot)) { watched.add(plot); io.observe(plot); }
      else if (watched.has(plot) && !played.has(plot)) play(plot);  // 화면 안에서 그려지기를 기다리던 차트
    });
    scanKpi();
  }
  new MutationObserver(scan).observe(document.body, {
    childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ['data-v'] });
  scan();
})();
"""


def install_reveal():
    """②~④용 스크롤 진입 스크립트를 앱 문서에 한 번만 넣어요(컴포넌트 iframe은 같은 출처라 접근할 수 있어요)."""
    import json
    script = _REVEAL_SCRIPT.replace("__KINDS__", json.dumps(REVEAL_KINDS))
    # 높이 0 컴포넌트도 요소 사이 간격을 차지해서, 감싼 상자를 레이아웃에서 빼요(스크립트는 그대로 실행돼요).
    st.html("<style>.st-key-reveal_host, [data-testid='stLayoutWrapper']:has(> .st-key-reveal_host) "
            "{ display: none; }</style>")
    with st.container(key="reveal_host"):
        components.html(
            f"<script>(function(){{window.parent.__rvKinds={json.dumps(REVEAL_KINDS)};var d=window.parent.document;"
            "if(d.getElementById('rv-script'))return;var s=d.createElement('script');s.id='rv-script';"
            f"s.textContent={json.dumps(script)};d.head.appendChild(s);}})();</script>",
            height=0,
        )


def kpi_card(label, scope, value, unit, series_or_none, start, end):
    """지표 카드: 큰 숫자 아래에 비교 기준 연도와 증감률(색 + ▲▼ + +/− 기호)을 함께 적어요."""
    if series_or_none is None or start == end:
        delta = "<div class='kpi-delta'>비교 연도를 2개 이상 고르면 증감률이 보여요</div>"
    else:
        change = 100 * (series_or_none.at[end] / series_or_none.at[start] - 1)
        direction, arrow = ("up", "▲") if change >= 0 else ("down", "▼")
        delta = (f"<div class='kpi-delta'><b class='{direction}'>{arrow} {slot_number(pct(change))}</b> "
                 f"· {start}년 대비</div>")
    return (f"<div class='kpi'><div class='kpi-label'>{label}</div><div class='kpi-scope'>{scope}</div>"
            f"<div class='kpi-value'>{slot_number(value)}<small>{unit}</small></div>{delta}</div>")


def slot_number(text):
    """카드 숫자를 슬롯머신처럼 굴릴 수 있게 감싸요. 실제 숫자는 그대로 두고, 스크립트가 그 위에 릴을 겹쳐 돌려요."""
    return f"<span class='kpi-num' data-v='{text}'>{text}</span>"


def section(title, guide=None):
    """구역 사이에 얇은 구분선을 두고, 짧은 제목 아래에 '읽는 기준'을 한 줄로 적어요."""
    st.divider()
    st.subheader(title)
    if guide:
        st.caption(f"**읽는 기준** · {guide}")


def footnote(text):
    st.markdown(f"<p class='footnote'>주: {text}</p>", unsafe_allow_html=True)


def luxury_brands():
    """5년치가 모두 확인된 고급 수입차 브랜드(13개)."""
    return [brand for group in LUXURY_GROUPS for brand in GROUPS[group] if COUNTS[brand].notna().all()]


def ev_view():
    """전기차 비교 탭: 테슬라·BYD·폴스타를 고급 수입차 합계, 소득과 나란히 둬요. 왼쪽 필터와는 따로 움직여요."""
    first, last = YEARS[0], YEARS[-1]
    points = YEARS[1:]
    luxury = luxury_brands()
    lux = COUNTS[luxury].sum(axis=1).astype(float)
    tesla = COUNTS["테슬라"].astype(float)
    ev_brands = GROUPS["전기차"]
    ev_color = GROUP_COLORS["전기차"]

    st.markdown(f"<div class='filter-line'><span class='filter-chip'>{first}–{last}년 · 테슬라·BYD·폴스타</span>"
                "<span class='filter-hint'>왼쪽 필터는 ‘고급 수입차’ 탭에만 적용돼요</span></div>", unsafe_allow_html=True)

    ev_total = int(COUNTS.loc[last, ev_brands].sum())
    launch = ", ".join(f"{brand} {year}년" for brand, year in LAUNCH.items())
    cards = [
        kpi_card("테슬라 등록", f"{last}년", f"{int(tesla.at[last]):,}", "대", tesla, first, last),
        (f"<div class='kpi'><div class='kpi-label'>전기차 3개 브랜드</div>"
         f"<div class='kpi-scope'>{last}년 · 테슬라·BYD·폴스타 합계</div>"
         f"<div class='kpi-value'>{slot_number(f'{ev_total:,}')}<small>대</small></div>"
         f"<div class='kpi-delta'>국내 출시 {launch} · {first}년과 합계 비교 불가</div></div>"),
        kpi_card("비교 · 고급 수입차", f"{last}년 · {len(luxury)}개 브랜드 합계", f"{int(lux.at[last]):,}", "대", lux, first, last),
    ]
    st.markdown(f"<div class='kpi-grid'>{''.join(cards)}</div>", unsafe_allow_html=True)

    tesla_change = 100 * (tesla.at[last] / tesla.at[first] - 1)
    lux_change = 100 * (lux.at[last] / lux.at[first] - 1)
    income_up = [year for year in points if GNI_GROWTH.at[year] > 0]
    tesla_growth = 100 * tesla.pct_change()
    contrast = "와 반대로" if (tesla_change > 0) != (lux_change > 0) else "보다 훨씬 크게"
    line = (f"테슬라는 {first}년보다 <b>{pct(tesla_change)}</b> 늘어, 같은 기간 고급 수입차 {len(luxury)}개 브랜드"
            f"({pct(lux_change)}){contrast} 움직였어요. 소득이 늘어난 {', '.join(f'{y}년' for y in income_up)}에 테슬라도 늘었지만, "
            f"증가 폭({', '.join(pct(tesla_growth.at[y]) for y in income_up)})이 소득"
            f"({', '.join(pct(GNI_GROWTH.at[y]) for y in income_up)})과 비교할 수 없을 만큼 커요. "
            "신차 출시·가격 인하·보조금 같은 전기차만의 사정이 크게 작용해서, 고급 수입차 합계와 따로 봐요.")
    st.markdown(f"<div class='ev-note'><strong>전기차는 왜 따로 볼까</strong><span>{line}</span></div>",
                unsafe_allow_html=True)

    section("소득·고급 수입차·테슬라 추이", f"{first}년 = 100 · 선 끝 숫자는 {last}년 지수")
    show(index_chart(YEARS, [
        (GNI_NAME, GNI, "만 원", GNI_COLOR, GNI_SYMBOL, "solid"),
        ("고급 수입 브랜드 합계", lux, "대", SELECTED_COLOR, SELECTED_SYMBOL, "solid"),
        ("테슬라", tesla, "대", ev_color, "triangle-up", "solid"),
    ]), "ev_trend")
    footnote(f"고급 수입 = 5년치가 모두 확인된 {len(luxury)}개 브랜드 합계 · 테슬라만 5년치가 있어 선으로 비교")

    section("연도별 전년 대비 변화", f"{points[0]}–{last}년 각 해의 전년 대비 변화율(%)")
    show(change_bars(points, [
        (f"{GNI_NAME} 증가율", GNI_GROWTH.loc[points], GNI_COLOR, ""),
        ("고급 수입 브랜드 합계 증감률", (100 * lux.pct_change()).loc[points], SELECTED_COLOR, ""),
        ("테슬라 증감률", (100 * tesla.pct_change()).loc[points], ev_color, ""),
    ]), "ev_yoy")

    section("전기차 브랜드별 등록 (5개년)", f"{first}–{last}년 · 연도는 막대 무늬와 레이블로 구분 · KAIDA 수입 승용차")
    data = load_brand_data()
    shown = data[data["브랜드"].isin(ev_brands)]
    order = brand_rank(shown).index.tolist()
    st.caption("미출시(빈 칸) · " + ", ".join(f"{brand} {year}년 국내 출시" for brand, year in LAUNCH.items()))
    show(ranking_chart(shown, order, True, float(shown["신규등록대수"].max())), "ev_brands")
    footnote("테슬라 수치는 KAIDA·카이즈유 집계를 보도로 인용해, 해마다 출처가 조금 달라요(아래 출처 참고).")


def luxury_view(start, end, groups, options, picked):
    """고급 수입차 탭: 왼쪽 필터에 따라 결론 문장, 지표 카드, 차트 ①–④가 바뀌어요."""
    st.markdown(f"<div class='filter-line'><span class='filter-chip'>{filter_summary(start, end, groups, picked)}</span>"
                "<span class='filter-hint'>왼쪽 위 » 버튼에서 필터 변경</span></div>", unsafe_allow_html=True)
    if not groups:
        st.info("왼쪽 필터에서 비교할 세그먼트를 하나 이상 선택해 주세요.")
        return

    brands = picked or options
    years = list(range(start, end + 1))
    points = years[1:]
    selected = COUNTS[brands]
    comparable = selected.columns[selected.notna().all()].tolist()
    excluded = [brand for brand in COUNTS.columns if brand in brands and brand not in comparable]
    totals = selected[comparable].sum(axis=1).astype(float) if comparable else None
    brand_scope = f"5년치가 모두 확인된 {len(comparable)}개 브랜드 합계" + (f"(제외: {', '.join(excluded)})" if excluded else "")

    # 결과 문장: 기존 계산(yoy_result)을 그대로 써서 필터에 맞춰 바뀌어요.
    headline, details = yoy_summary(points, totals)
    if headline:
        st.markdown(f"<div class='result'><strong>{headline}</strong>"
                    + (f"<span>{details}</span>" if details else "")
                    + f"<span class='limit'><b>데이터 한계</b> · 비교할 해가 {len(points)}개뿐이라 상관을 단정하기 어려움 · "
                    "상관이어도 소득이 원인이라는 뜻은 아님 · 공식 수입사 신규등록만(병행수입 제외)</span></div>",
                    unsafe_allow_html=True)

    # 같은 높이의 지표 3개. 고급 수입차는 집계 대상(브랜드 수)을 카드 안에 바로 적어요.
    cards = [
        kpi_card("1인당 실질 GNI", f"{end}년", f"{GNI.at[end]:,}", "만 원", GNI, start, end),
        kpi_card("전국 신규등록", f"{end}년 · 전 차종", f"{MARKET.at[end]:,}", "대", MARKET, start, end),
    ]
    if totals is not None:
        scope = f"{end}년 · {len(comparable)}개 브랜드 합계" + (f" (제외 {len(excluded)}개)" if excluded else "")
        cards.append(kpi_card("고급 수입차 등록", scope, f"{int(totals.at[end]):,}", "대", totals, start, end))
    else:
        cards.append("<div class='kpi'><div class='kpi-label'>고급 수입차 등록</div>"
                     "<div class='kpi-scope'>5년치가 모두 확인된 브랜드 없음</div><div class='kpi-value'>미확인</div></div>")
    st.markdown(f"<div class='kpi-grid'>{''.join(cards)}</div>", unsafe_allow_html=True)

    section("① 소득과 신규등록 추이", f"선택 기간의 첫해({start}년) = 100 · 선 끝 숫자는 {end}년 지수")
    show(trend_chart(years, totals, "고급 수입 브랜드 합계"), "imports_trend")
    footnote(f"전국 = 승용·승합·화물·특수차 전체 신규등록 · 고급 수입 = {brand_scope}")

    section("② 연도별 전년 대비 변화",
            f"{points[0]}–{end}년 각 해의 전년 대비 변화율(%) · 비교 연도 {len(points)}개" if points else None)
    if not points:
        st.info("비교 기간을 2개 연도 이상으로 넓히면 전년 대비 변화를 볼 수 있어요.")
    else:
        show(yoy_chart(points, totals, "고급 수입 브랜드 합계"), "imports_yoy")
        footnote(f"고급 수입 = {brand_scope}")

    section(f"③ 세그먼트별 등록 변화 ({start}→{end}년)",
            f"{start}년 대비 {end}년 변화율, 괄호는 대수 · 빗금 막대는 세그먼트 전체")
    if start == end or not comparable:
        st.info("두 연도와 5년치가 확인된 브랜드를 선택하면 세그먼트별 변화가 표시돼요.")
    else:
        show(segment_change_chart(comparable, start, end), "imports_segments")
        footnote(f"{brand_scope}")

    section("④ 브랜드별 등록")
    show_brand_explorer(groups, brands, picked)

    with st.expander("연도별 데이터 · 참고 통계"):
        table = selected.loc[years].T
        table.columns = [f"{year}년" for year in years]
        table.insert(0, "세그먼트", [BRAND_GROUP[brand] for brand in table.index])
        st.dataframe(table.astype("string").fillna("미확인"))
        if totals is not None and len(points) >= 3:
            brand_growth = (100 * totals.pct_change()).loc[points]
            market_growth = (100 * MARKET.pct_change()).loc[points]
            income = GNI_GROWTH.loc[points]
            st.caption(
                f"참고 · 소득 증가율과 등록 증감률의 피어슨 상관계수: 고급 수입 r = {income.corr(brand_growth):+.2f}, "
                f"전국 r = {income.corr(market_growth):+.2f}. 관측 연도가 {len(points)}개뿐이라 결론으로 쓰기 어려워요."
            )


def legacy_page():
    """기존 대시보드: 국민소득과 고급 수입차(처음 접속하면 보이는 페이지)."""
    st.html(PAGE_CSS)
    st.html(REVEAL_CSS)
    install_reveal()
    start, end, groups, options, picked = sidebar_filters()

    st.title("국민소득과 고급 수입차")
    st.markdown("<p class='subtitle'>소득이 늘어난 해, 고급 수입차 등록도 늘었을까?</p>", unsafe_allow_html=True)
    luxury_tab, ev_tab = st.tabs(["고급 수입차", "전기차 비교"])
    with luxury_tab:
        luxury_view(start, end, groups, options, picked)
    with ev_tab:
        ev_view()

    # 하단: 출처는 두 탭 공통으로 항상 보여요.
    section("출처와 집계 기준")
    st.caption("브랜드 수치는 KAIDA 회원사 수입 승용차, 전국 수치는 국토교통부 전 차종 신규등록이에요. "
               "세그먼트 분류는 이 프로젝트의 기준이고, 2025년 국민총소득은 잠정치예요. "
               "고급 수입차 합계와 ①–③은 2021–2025년 5년치가 모두 확인된 브랜드만 집계해요. "
               "전기차(테슬라·BYD·폴스타)는 ‘전기차 비교’ 탭에서 따로 보여 주고, 고급 수입차 합계에는 넣지 않아요. "
               "테슬라 2021–2022년 값은 카이즈유 집계를 인용해 다른 해와 출처가 조금 달라요.")
    st.markdown("\n".join(f"- [{label}]({url})" for label, url in SOURCES.items()))


def ev_dashboard_page():
    """전기차 대시보드: 수입 BEV 신규등록(ev_page.py). 카드·차트 모양은 기존 대시보드 함수를 그대로 써요."""
    st.html(PAGE_CSS)
    # 카드 숫자 슬롯 릴은 페이지를 옮겨도 스크립트가 남아 있어서, 릴 스타일도 같이 넣어야 소수점 띠가 안 보여요.
    st.html(REVEAL_CSS)
    install_reveal()
    ev_page.render({"style": style, "show": show, "section": section, "footnote": footnote,
                    "slot_number": slot_number, "pct": pct})


def income_dashboard_page():
    """핵심 질문: 소득이 늘면 수입차 등록도 늘까?(2000~2025년, income_page.py)"""
    st.html(PAGE_CSS)
    # 카드 숫자 슬롯 릴은 페이지를 옮겨도 스크립트가 남아 있어서, 릴 스타일도 같이 넣어야 소수점 띠가 안 보여요.
    st.html(REVEAL_CSS)
    install_reveal()
    income_page.render({"style": style, "show": show, "section": section, "footnote": footnote,
                        "slot_number": slot_number, "pct": pct})


def unified(focus=None):
    """통합 대시보드 한 페이지(unified_page.py). 예전 /income · /ev 주소는 같은 화면의 해당 구역으로 이어져요."""
    st.html(PAGE_CSS)
    st.html(REVEAL_CSS)
    install_reveal()
    unified_page.render({"style": style, "show": show, "pct": pct, "footnote": footnote,
                         "counts": COUNTS, "groups": GROUPS, "lux13": luxury_brands(), "launch": LAUNCH,
                         "luxury_groups": LUXURY_GROUPS, "market": MARKET, "sources": SOURCES}, focus)


def unified_income():
    unified("income")


def unified_ev():
    unified("ev")


def main():
    st.set_page_config(page_title="소득과 수입차 등록", page_icon="🚗", layout="wide",
                       initial_sidebar_state="expanded")
    # 메뉴는 숨기고 한 페이지만 보여 줘요. 예전 링크(/income, /ev)도 같은 통합 화면으로 열려요.
    page = st.navigation([
        st.Page(unified, title="소득과 수입차 등록", default=True),
        st.Page(unified_income, title="소득과 수입차 등록 · 장기 흐름", url_path="income"),
        st.Page(unified_ev, title="소득과 수입차 등록 · 수입 전기차", url_path="ev"),
    ], position="hidden")
    page.run()

main()
