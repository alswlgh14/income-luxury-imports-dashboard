"""전기차 대시보드: 국내 수입 배터리 전기차(BEV) 신규등록.

데이터는 data/ev_registrations.csv(scripts/build_ev_data.py로 생성)만 읽어요. 두 가지 기준이 함께 들어 있어요.
- 월(모델): DataFact 등록 자료(국토교통부·한국교통안전공단)의 BEV 모델 · 2024-01~2026-10 · 병행수입 포함 → 차트 ①②③과 카드
- 월: KAIDA 회원사 브랜드 합계(전기차 전용 브랜드) · 2021-01~2026-10 → 장기 추이와 대조
모양(카드·차트 테마)은 기존 대시보드의 함수를 그대로 받아 써요.
"""
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

DATA = Path(__file__).resolve().parent / "data" / "ev_registrations.csv"
DOC_URL = "https://github.com/alswlgh14/income-luxury-imports-dashboard/blob/main/data/EV_DATA.md"
LAST_MONTH = "2026-10"
COLLECTED = "2026-12-04"
MODEL, KAIDA_MONTH, PRESS = "월(모델)", "월", "1~11월 누적"

EV_ONLY, LEGACY = "전기차 전용 브랜드", "기존 수입차 브랜드"
GROUP_ORDER = [EV_ONLY, LEGACY]
GROUP_COLORS = {EV_ONLY: "#C2418F", LEGACY: "#2F6DB5"}
BRAND_COLORS = {
    "테슬라": "#C2418F", "BYD": "#E07B28", "폴스타": "#7B52C1", "지커": "#0F8A7E",
    "BMW": "#1F4E8C", "아우디": "#5B8BD0", "포르쉐": "#8E68D4", "메르세데스-벤츠": "#2F6DB5", "볼보": "#7FA3D6",
}
# 수입 BEV 전체(모든 브랜드, KAIDA 연료별). 기간이 정확히 같을 때만 비중을 보여 줘요.
MARKET_BEV = {("2025-01", "2025-10"): 73288, ("2026-01", "2026-10"): 147006, ("2025-01", "2025-12"): 91253}


def load():
    data = pd.read_csv(DATA, dtype=str, encoding="utf-8-sig")
    data["신규등록_대수"] = pd.to_numeric(data["신규등록_대수"])
    return data


def month_label(ym):
    return f"{ym[:4]}년 {int(ym[5:])}월"


def period_label(start, end):
    if start == end:
        return month_label(start)
    if start[:4] == end[:4]:
        return f"{start[:4]}년 {int(start[5:])}~{int(end[5:])}월"
    return f"{month_label(start)}~{month_label(end)}"


def shift_year(ym, years=-1):
    return f"{int(ym[:4]) + years}-{ym[5:]}"


def month_range(start, end):
    return [period.strftime("%Y-%m") for period in pd.period_range(start, end, freq="M")]


def first_model_month(data):
    return data.loc[data["기간_단위"] == MODEL, "기간_시작"].min()


def sidebar(data):
    """전기차 페이지 필터: 기간 → 비교 그룹 → 브랜드 → 모델(고른 브랜드의 모델만)."""
    models_df = data[data["기간_단위"] == MODEL]
    months = sorted(models_df["기간_시작"].unique())
    with st.sidebar:
        st.header("필터")
        st.caption("전기차 대시보드에만 적용돼요. 카드와 차트 ①②③은 등록 자료(DataFact)의 BEV 모델을 더한 값이에요.")
        start, end = st.select_slider("기간 (월)", options=months, value=(months[0], months[-1]),
                                      format_func=month_label, key="ev_period")
        groups = st.multiselect("비교 그룹", GROUP_ORDER, default=GROUP_ORDER, key="ev_groups")
        options = [brand for group in groups
                   for brand in models_df.loc[models_df["비교_그룹"] == group, "브랜드"].drop_duplicates()]
        if "ev_brands" not in st.session_state:
            st.session_state["ev_brands"] = options
        current = st.session_state["ev_brands"]
        kept = [brand for brand in current if brand in options]
        if kept != current:
            st.session_state["ev_brands"] = kept
        brands = st.multiselect("브랜드", options, key="ev_brands", placeholder="브랜드를 골라 주세요")
        models_all = (models_df[models_df["브랜드"].isin(brands)]
                      .groupby("모델")["신규등록_대수"].sum().sort_values(ascending=False).index.tolist())
        current = st.session_state.get("ev_models", [])
        if [model for model in current if model in models_all] != current:
            st.session_state["ev_models"] = [model for model in current if model in models_all]
        models = st.multiselect("모델", models_all, key="ev_models",
                                placeholder="비워 두면 고른 브랜드의 모든 BEV 모델")
    return start, end, groups, brands, models


def scoped(data, start, end, groups, brands, models):
    rows = data[(data["기간_단위"] == MODEL) & data["비교_그룹"].isin(groups) & data["브랜드"].isin(brands)
                & data["기간_시작"].between(start, end)]
    return rows[rows["모델"].isin(models)] if models else rows


def kpi_html(label, scope, value, unit, delta, slot_number):
    value_html = f"{slot_number(value)}<small>{unit}</small>" if unit else value
    return (f"<div class='kpi'><div class='kpi-label'>{label}</div><div class='kpi-scope'>{scope}</div>"
            f"<div class='kpi-value'>{value_html}</div><div class='kpi-delta'>{delta}</div></div>")


def change_delta(now, before, basis_text, slot_number, pct):
    change = 100 * (now / before - 1)
    direction, arrow = ("up", "▲") if change >= 0 else ("down", "▼")
    return f"<b class='{direction}'>{arrow} {slot_number(pct(change))}</b> · {basis_text}"


def prev_window(data, start, end):
    """전년 같은 달 구간. 12개월 이하이고 자료 범위 안일 때만 돌려줘요."""
    if len(month_range(start, end)) > 12:
        return None, "12개월 이하 구간을 고르면 전년 같은 달과 비교해요"
    prev_start, prev_end = shift_year(start), shift_year(end)
    first = first_model_month(data)
    if prev_start < first:
        return None, f"{period_label(prev_start, prev_end)}은 자료 범위({month_label(first)}~) 밖이라 비교를 생략해요"
    return (prev_start, prev_end), None


def kpis(data, start, end, groups, brands, models, h):
    slot_number = h["slot_number"]
    rows = scoped(data, start, end, groups, brands, models)
    total = int(rows["신규등록_대수"].sum())
    hidden = int(rows["신규등록_대수"].isna().sum())
    window, reason = prev_window(data, start, end)
    if window:
        before = scoped(data, *window, groups, brands, models)["신규등록_대수"].sum()
        delta = (change_delta(total, before, f"{period_label(*window)} 대비", slot_number, h["pct"]) if before
                 else f"{period_label(*window)} 같은 범위 등록이 없어 증감률을 생략해요")
    else:
        delta = reason
    if hidden:
        delta += f"<br>비공개(5대 미만) {hidden}칸은 합계에서 빠져요"
    cards = [kpi_html("집계 대상 브랜드 BEV 합계",
                      f"{period_label(start, end)} · {rows['브랜드'].nunique()}개 브랜드 · {rows['모델'].nunique()}개 모델",
                      f"{total:,}", "대", delta, slot_number)]

    by_group = rows.groupby("비교_그룹")["신규등록_대수"].sum()
    if total and len(by_group) == 2:
        cards.append(kpi_html("기존 수입차 브랜드 비중", f"{period_label(start, end)} · 집계 대상 BEV 중",
                              f"{100 * by_group[LEGACY] / total:.1f}", "%",
                              f"전기차 전용 {by_group[EV_ONLY]:,.0f}대 · 기존 브랜드 {by_group[LEGACY]:,.0f}대",
                              slot_number))
    else:
        cards.append(kpi_html("그룹 구성", "두 그룹을 모두 고르면 기존 브랜드 비중이 보여요", "—", "",
                              ", ".join(groups) or "그룹 없음", slot_number))

    market = MARKET_BEV.get((start, end))
    all_brands = set(data.loc[data["기간_단위"] == MODEL, "브랜드"])
    if market and not models and set(brands) == all_brands:
        cards.append(kpi_html("수입 BEV 전체 대비", f"{period_label(start, end)} · KAIDA 연료별 수입 전기차 {market:,}대",
                              f"{100 * total / market:.1f}", "%",
                              "집계 대상 9개 브랜드 ÷ 수입 BEV 전체 · 등록 자료엔 병행수입이 있어 기준이 조금 달라요",
                              slot_number))
    else:
        cards.append(kpi_html("집계 기간", f"{period_label(start, end)} · 마지막 집계 월 {month_label(LAST_MONTH)}",
                              f"{len(month_range(start, end))}", "개월",
                              "9개 브랜드를 모두 고르고 2025년 1~10월·1~12월, 2026년 1~10월을 고르면 "
                              "수입 BEV 전체 대비 비중이 보여요", slot_number))
    st.markdown(f"<div class='kpi-grid'>{''.join(cards)}</div>", unsafe_allow_html=True)


def group_trend(rows, start, end, style):
    """① 두 그룹의 월별 BEV 신규등록(같은 달끼리)."""
    months = month_range(start, end)
    dates = pd.to_datetime([f"{month}-01" for month in months])
    fig = go.Figure()
    for group in GROUP_ORDER:
        sub = rows[rows["비교_그룹"] == group]
        if sub.empty:
            continue
        values = sub.groupby("기간_시작")["신규등록_대수"].sum().reindex(months, fill_value=0)
        fig.add_scatter(x=dates, y=values, name=f"{group} ({sub['브랜드'].nunique()}개)", mode="lines+markers",
                        line=dict(color=GROUP_COLORS[group], width=3), marker=dict(size=6),
                        customdata=[month_label(month) for month in months],
                        hovertemplate="%{customdata}<br>" + group + " %{y:,.0f}대<extra></extra>")
    fig.update_yaxes(title="BEV 신규등록(대)", tickformat=",", rangemode="tozero")
    fig.update_xaxes(tickformat="%Y.%m", dtick="M3" if len(months) > 12 else "M1")
    return style(fig, 380)


def legacy_bars(data, rows, start, end, brands, models, style):
    """② 기존 수입차 5개 브랜드의 BEV 신규등록 · 전년 같은 달 구간이 자료 안에 있으면 나란히."""
    legacy = rows[rows["비교_그룹"] == LEGACY]
    if legacy.empty:
        return None
    now = legacy.groupby("브랜드")["신규등록_대수"].sum().sort_values(ascending=False)
    fig = go.Figure()
    window, _ = prev_window(data, start, end)
    if window:
        prev = (scoped(data, *window, [LEGACY], brands, models).groupby("브랜드")["신규등록_대수"].sum()
                .reindex(now.index).fillna(0))
        fig.add_bar(x=now.index, y=prev, name=period_label(*window), marker_color="#C9D6EA",
                    text=[f"{value:,.0f}" for value in prev], textposition="outside", cliponaxis=False,
                    hovertemplate="%{x}<br>" + period_label(*window) + "<br>BEV %{y:,.0f}대<extra></extra>")
    label = period_label(start, end)
    fig.add_bar(x=now.index, y=now.values, name=label,
                marker_color=[BRAND_COLORS.get(brand, "#2F6DB5") for brand in now.index],
                text=[f"{value:,.0f}" for value in now.values], textposition="outside", cliponaxis=False,
                hovertemplate="%{x}<br>" + label + "<br>BEV %{y:,.0f}대<extra></extra>")
    fig.update_layout(barmode="group", bargap=0.3)
    fig.update_yaxes(title="BEV 신규등록(대)", tickformat=",")
    return style(fig, 380)


def model_ranking(rows, start, end, style):
    """③ 고른 브랜드의 BEV 모델별 순위(상위 20)."""
    ranking = (rows.groupby(["브랜드", "모델"], as_index=False)["신규등록_대수"].sum()
               .sort_values("신규등록_대수", ascending=False).head(20).iloc[::-1])
    if ranking.empty:
        return None
    label = period_label(start, end)
    names = ranking["모델"] + " · " + ranking["브랜드"]
    fig = go.Figure()
    for brand in ranking["브랜드"].drop_duplicates()[::-1]:
        mask = ranking["브랜드"] == brand
        fig.add_bar(y=names[mask], x=ranking.loc[mask, "신규등록_대수"], orientation="h", name=brand,
                    marker_color=BRAND_COLORS.get(brand),
                    text=[f"{value:,.0f}대" for value in ranking.loc[mask, "신규등록_대수"]],
                    textposition="outside", cliponaxis=False,
                    hovertemplate=label + "<br>%{y} %{x:,.0f}대<extra></extra>")
    fig.update_yaxes(categoryorder="array", categoryarray=names.tolist())
    fig.update_xaxes(title="BEV 신규등록(대)", tickformat=",", range=[0, ranking["신규등록_대수"].max() * 1.18])
    return style(fig, 120 + 30 * len(ranking))


def kaida_check(data, start, end, brands):
    """KAIDA(협회)와 DataFact(등록 자료) 대조표."""
    out = []
    model = data[data["기간_단위"] == MODEL]
    for brand in brands:
        kaida = data[(data["기간_단위"] == KAIDA_MONTH) & (data["브랜드"] == brand) & data["기간_시작"].between(start, end)]
        if not kaida.empty and kaida["신규등록_대수"].notna().all():
            k_val = kaida["신규등록_대수"].sum()
            d_val = model.loc[(model["브랜드"] == brand) & model["기간_시작"].between(start, end), "신규등록_대수"].sum()
            basis = f"KAIDA 브랜드 월별 합계 · {period_label(start, end)}"
        else:
            press = data[(data["기간_단위"] == PRESS) & (data["브랜드"] == brand)]
            press = press[press["기간_시작"].str[:4].between(start[:4], end[:4])]
            if press.empty:
                out.append({"브랜드": brand, "비교 기준": "같은 범위 KAIDA 자료 없음", "KAIDA": None,
                            "등록 자료 BEV 모델 합": None, "차이": None})
                continue
            year = press["기간_시작"].str[:4].max()
            k_val = press.loc[press["기간_시작"].str[:4] == year, "신규등록_대수"].sum()
            d_val = model.loc[(model["브랜드"] == brand) & model["기간_시작"].between(f"{year}-01", f"{year}-11"),
                              "신규등록_대수"].sum()
            basis = f"KAIDA 인용 보도 BEV · {year}년 1~11월"
        out.append({"브랜드": brand, "비교 기준": basis, "KAIDA": int(k_val), "등록 자료 BEV 모델 합": int(d_val),
                    "차이": f"{100 * (d_val / k_val - 1):+.1f}%" if k_val else None})
    table = pd.DataFrame(out)
    for column in ["KAIDA", "등록 자료 BEV 모델 합"]:
        table[column] = table[column].map(lambda value: "—" if pd.isna(value) else f"{int(value):,}")
    table["차이"] = table["차이"].fillna("—")
    return table


def kaida_long(data, brands, style):
    """전기차 전용 브랜드의 KAIDA 월별 합계(2021~)."""
    rows = data[(data["기간_단위"] == KAIDA_MONTH) & data["브랜드"].isin(brands) & data["신규등록_대수"].notna()]
    if rows.empty:
        return None
    months = sorted(m for m in data.loc[data["기간_단위"] == KAIDA_MONTH, "기간_시작"].unique()
                    if m >= rows["기간_시작"].min())
    dates = pd.to_datetime([f"{month}-01" for month in months])
    fig = go.Figure()
    for brand in rows["브랜드"].drop_duplicates():
        values = rows[rows["브랜드"] == brand].set_index("기간_시작")["신규등록_대수"].reindex(months)
        fig.add_bar(x=dates, y=values, name=brand, marker_color=BRAND_COLORS.get(brand),
                    customdata=[month_label(month) for month in months],
                    hovertemplate="%{customdata}<br>" + brand + " %{y:,.0f}대<extra></extra>")
    fig.update_layout(barmode="stack", bargap=0.15, legend=dict(traceorder="normal"))
    fig.update_yaxes(title="브랜드 신규등록(대)", tickformat=",")
    fig.update_xaxes(tickformat="%Y.%m", dtick="M6")
    return style(fig, 340)


def render(h):
    """h: 기존 대시보드의 모양 함수(style, show, section, footnote, slot_number, pct)."""
    data = load()
    start, end, groups, brands, models = sidebar(data)

    st.title("수입 전기차 신규등록")
    st.markdown("<p class='subtitle'>국내에 새로 등록된 수입 배터리 전기차(BEV) · HEV·PHEV·수소차 제외</p>",
                unsafe_allow_html=True)
    picked = f"모델 {len(models)}개" if models else f"브랜드 {len(brands)}개"
    st.markdown(f"<div class='filter-line'><span class='filter-chip'>{period_label(start, end)} · "
                f"{', '.join(groups) or '그룹 없음'} · {picked}</span>"
                "<span class='filter-hint'>왼쪽 위 » 버튼에서 필터 변경</span></div>", unsafe_allow_html=True)
    if not groups or not brands:
        st.info("왼쪽 필터에서 비교 그룹과 브랜드를 하나 이상 골라 주세요.")
        return

    kpis(data, start, end, groups, brands, models, h)
    rows = scoped(data, start, end, groups, brands, models)

    h["section"]("① 두 그룹의 월별 신규등록",
                 f"{period_label(start, end)} · 같은 달끼리 비교 · 등록 자료(DataFact)의 BEV 모델 합")
    if rows.empty:
        st.info("고른 범위에 등록된 BEV가 없어요.")
    else:
        h["show"](group_trend(rows, start, end, h["style"]), "ev2_groups")
        h["footnote"]("등록 자료에는 병행수입이 들어 있어 KAIDA(회원사) 숫자와 조금 달라요(아래 대조표).")

    h["section"]("② 기존 수입차 브랜드의 전기차 신규등록",
                 "BMW·아우디·포르쉐·메르세데스-벤츠·볼보 · 고른 기간 합계 · 12개월 이하 구간은 전년 같은 달과 나란히")
    fig = legacy_bars(data, rows, start, end, brands, models, h["style"]) if LEGACY in groups else None
    if fig is None:
        st.info("비교 그룹과 브랜드에 기존 수입차 브랜드를 넣으면 보여요.")
    else:
        h["show"](fig, "ev2_legacy")
        h["footnote"]("포르쉐 마칸 일렉트릭은 등록 자료에서 내연기관 마칸과 이름이 같아 빠졌어요(포르쉐 BEV는 실제보다 적게 보여요). "
                      "볼보와 폴스타는 다른 브랜드로 셉니다.")

    h["section"]("③ 브랜드별 전기차 모델 순위", f"{period_label(start, end)} · 고른 브랜드·모델 · 상위 20개")
    fig = model_ranking(rows, start, end, h["style"])
    if fig is None:
        st.info("고른 범위에 모델별 등록이 없어요.")
    else:
        h["show"](fig, "ev2_models")
        h["footnote"]("5대 미만인 달은 ‘비공개’라 합계에서 빠져요. 이름만으로 BEV가 확정되는 모델만 넣었어요(분류 기준은 아래 문서).")

    h["section"]("자료 대조와 장기 추이")
    st.caption("**KAIDA(협회 회원사)와 등록 자료(DataFact) 대조** · 전기차 전용 브랜드는 KAIDA 월별 합계, "
               "기존 브랜드는 KAIDA 인용 보도의 1~11월 BEV와 비교해요.")
    st.dataframe(kaida_check(data, start, end, brands), hide_index=True, width="stretch")
    ev_brands = [brand for brand in brands if brand in set(data.loc[data["비교_그룹"] == EV_ONLY, "브랜드"])]
    fig = kaida_long(data, ev_brands, h["style"]) if EV_ONLY in groups else None
    if fig is not None:
        st.caption("**전기차 전용 브랜드 · KAIDA 월별 합계(2021~)** · 등록 자료가 시작하는 2024년보다 길게 볼 때. "
                   "테슬라는 2024년부터 협회 표에 나오고, BYD 2026년 8월 이후는 PHEV가 섞여 빼요.")
        h["show"](fig, "ev2_kaida")

    h["section"]("출처와 집계 기준")
    st.caption(f"마지막 집계 월: {month_label(LAST_MONTH)} 신규등록 · 수집일 {COLLECTED}. "
               "포함 브랜드: 전기차 전용 — 테슬라·폴스타·BYD·지커, 기존 수입차 — BMW·아우디·포르쉐·메르세데스-벤츠·볼보. "
               "수입 전기차 시장 전체가 아니므로 합계는 ‘집계 대상 브랜드 합계’로 적어요. 판매·출고량은 쓰지 않았어요.")
    st.markdown("\n".join([
        "- [DataFact 월별 신규등록 순위(국토교통부·한국교통안전공단 등록 자료)](https://datafact.org/release) · "
        "[집계 방법](https://datafact.org/auto/methodology)",
        "- [KAIDA 통계센터 · 승용 신규등록(브랜드 월별요약)](https://www.kaida.co.kr/ko/statistics/NewRegistList.do)",
        "- [파이낸셜뉴스 · 수입 전기차 브랜드별 1~11월(KAIDA 인용)](https://www.fnnews.com/news/202512111438421876)",
        "- [헤럴드경제 · 수입 BEV 전체 1~10월(KAIDA 인용)](https://mbiz.heraldcorp.com/article/10925767) · "
        "[라이센스뉴스 · 2025년 수입 BEV 전체](https://www.lcnews.co.kr/news/articleView.html?idxno=120625)",
        f"- [모델 분류 기준과 데이터 범위(data/EV_DATA.md)]({DOC_URL})",
    ]))
    with st.expander("정제 데이터 보기"):
        st.dataframe(data, hide_index=True, width="stretch")
