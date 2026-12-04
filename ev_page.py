"""전기차 대시보드: 국내 수입 배터리 전기차(BEV) 신규등록.

데이터는 data/ev_registrations.csv(scripts/build_ev_data.py로 생성)만 읽어요. 공개 원자료가 주는 범위가 브랜드마다 달라서,
차트마다 '자료가 지원하는 집계 범위'를 함께 적어요. 모양(카드·차트 테마)은 기존 대시보드의 함수를 그대로 받아 써요.
"""
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

DATA = Path(__file__).resolve().parent / "data" / "ev_registrations.csv"
DOC_URL = "https://github.com/alswlgh14/income-luxury-imports-dashboard/blob/main/data/EV_DATA.md"
LAST_MONTH = "2026-10"
COLLECTED = "2026-12-04"

EV_ONLY, LEGACY = "전기차 전용 브랜드", "기존 수입차 브랜드"
GROUP_ORDER = [EV_ONLY, LEGACY]
GROUP_COLORS = {EV_ONLY: "#C2418F", LEGACY: "#2F6DB5"}
BRAND_COLORS = {
    "테슬라": "#C2418F", "BYD": "#E07B28", "폴스타": "#7B52C1", "지커": "#0F8A7E",
    "BMW": "#1F4E8C", "아우디": "#5B8BD0", "포르쉐": "#8E68D4", "메르세데스-벤츠": "#2F6DB5", "볼보": "#9DB7DC",
}
MONTH_TOTAL = "(브랜드 합계)"

# 수입 BEV 전체(모든 브랜드, KAIDA 연료별). 기간이 정확히 같을 때만 '집계 대상 비중'을 계산해요.
MARKET_BEV = {
    ("2025-01", "2025-10"): (73288, "https://mbiz.heraldcorp.com/article/10925767"),
    ("2026-01", "2026-10"): (147006, "https://mbiz.heraldcorp.com/article/10925767"),
    ("2025-01", "2025-12"): (91253, "https://www.lcnews.co.kr/news/articleView.html?idxno=120625"),
}


def load():
    data = pd.read_csv(DATA, dtype=str, encoding="utf-8-sig")
    data["신규등록_대수"] = pd.to_numeric(data["신규등록_대수"])
    return data


def month_label(ym):
    year, month = ym.split("-")
    return f"{year}년 {int(month)}월"


def period_label(start, end):
    if start == end:
        return month_label(start)
    if start[:4] == end[:4]:
        return f"{start[:4]}년 {int(start[5:])}~{int(end[5:])}월"
    return f"{month_label(start)}~{month_label(end)}"


def shift_year(ym, years=-1):
    return f"{int(ym[:4]) + years}-{ym[5:]}"


def sidebar(data):
    """전기차 페이지 필터: 기간 → 비교 그룹 → 브랜드 → 모델(고른 브랜드의 모델만)."""
    months = sorted(data.loc[data["기간_단위"] == "월", "기간_시작"].unique())
    with st.sidebar:
        st.header("필터")
        st.caption("전기차 대시보드에만 적용돼요. 자료마다 집계 단위가 달라, 각 차트 위에 실제로 쓴 기간을 적어 둬요.")
        start, end = st.select_slider("기간 (월)", options=months, value=("2024-01", months[-1]),
                                      format_func=month_label, key="ev_period")
        groups = st.multiselect("비교 그룹", GROUP_ORDER, default=GROUP_ORDER, key="ev_groups")
        options = [brand for group in groups
                   for brand in data.loc[data["비교_그룹"] == group, "브랜드"].drop_duplicates()]
        current = st.session_state.get("ev_brands", options)
        kept = [brand for brand in current if brand in options]
        if "ev_brands" not in st.session_state or kept != current:
            st.session_state["ev_brands"] = kept or options
        brands = st.multiselect("브랜드", options, key="ev_brands")
        model_rows = data[data["브랜드"].isin(brands) & ~data["모델"].str.startswith(("(", "모델 미확인"))]
        models_all = model_rows["모델"].drop_duplicates().tolist()
        current = st.session_state.get("ev_models", [])
        if [model for model in current if model in models_all] != current:
            st.session_state["ev_models"] = [model for model in current if model in models_all]
        models = st.multiselect("모델", models_all, key="ev_models",
                                placeholder="비워 두면 확인된 모든 모델" if models_all else "고른 브랜드에 모델별 자료 없음",
                                disabled=not models_all)
    return start, end, groups, brands, models


def monthly_scope(data, start, end, brands):
    """선택 기간·브랜드의 월별 BEV(전기차 전용 브랜드만 월별 자료가 있어요)."""
    rows = data[(data["기간_단위"] == "월") & data["브랜드"].isin(brands)
                & data["기간_시작"].between(start, end)]
    return rows


def kpi_html(label, scope, value, unit, delta, slot_number):
    value_html = f"{slot_number(value)}<small>{unit}</small>" if unit else value
    return (f"<div class='kpi'><div class='kpi-label'>{label}</div><div class='kpi-scope'>{scope}</div>"
            f"<div class='kpi-value'>{value_html}</div><div class='kpi-delta'>{delta}</div></div>")


def change_delta(now, before, basis_text, slot_number, pct):
    change = 100 * (now / before - 1)
    direction, arrow = ("up", "▲") if change >= 0 else ("down", "▼")
    return f"<b class='{direction}'>{arrow} {slot_number(pct(change))}</b> · {basis_text}"


def kpis(data, start, end, groups, brands, h):
    slot_number, pct = h["slot_number"], h["pct"]
    cards = []
    ev_brands = [brand for brand in brands if brand in set(data.loc[data["비교_그룹"] == EV_ONLY, "브랜드"])]
    rows = monthly_scope(data, start, end, ev_brands)
    known = rows.dropna(subset=["신규등록_대수"])
    missing = rows[rows["신규등록_대수"].isna()]
    total = int(known["신규등록_대수"].sum())
    scope = f"{period_label(start, end)} · 월별 자료가 있는 {known['브랜드'].nunique()}개 브랜드"
    if EV_ONLY not in groups or not ev_brands:
        cards.append(kpi_html("집계 대상 브랜드 합계", "전기차 전용 브랜드를 고르면 월별 합계가 보여요", "—", "",
                              "기존 수입차 브랜드는 월별 자료가 없어요", slot_number))
    else:
        # 전년 같은 달 구간과 비교: 한 해 안의 구간이고, 두 구간 모두 같은 브랜드에 빠진 달이 없을 때만
        prev = monthly_scope(data, shift_year(start), shift_year(end), ev_brands)
        same_brands = sorted(known["브랜드"].unique())
        prev = prev[prev["브랜드"].isin(same_brands)]
        if start[:4] != end[:4]:
            delta = "한 해 안의 구간을 고르면 전년 같은 달과 비교해요"
        elif missing.shape[0] or prev.empty or prev["신규등록_대수"].isna().any() or prev["신규등록_대수"].sum() == 0:
            delta = f"{period_label(shift_year(start), shift_year(end))} 같은 범위 자료가 없어 증감률을 생략해요"
        else:
            delta = change_delta(total, prev["신규등록_대수"].sum(),
                                 f"{period_label(shift_year(start), shift_year(end))} 대비", slot_number, pct)
        if missing.shape[0]:
            gap = ", ".join(f"{brand} {count}개월" for brand, count in missing["브랜드"].value_counts().items())
            delta = f"자료 없음 제외: {gap}<br>" + delta
        cards.append(kpi_html("집계 대상 브랜드 합계", scope, f"{total:,}", "대", delta, slot_number))

    market = MARKET_BEV.get((start, end))
    all_ev = set(data.loc[data["비교_그룹"] == EV_ONLY, "브랜드"])
    if market and EV_ONLY in groups and set(ev_brands) == all_ev:
        note = "집계 대상 브랜드 합계 ÷ 수입 BEV 전체"
        if not missing.empty:
            note += " · 자료 없음인 달은 0이 아니라 빠진 값이라, 실제 비중은 이보다 클 수 있어요"
        cards.append(kpi_html("수입 BEV 전체 중 비중", f"{period_label(start, end)} · KAIDA 연료별 수입 전기차 {market[0]:,}대",
                              f"{100 * total / market[0]:.1f}", "%", note, slot_number))
    else:
        n_months = (int(end[:4]) - int(start[:4])) * 12 + int(end[5:]) - int(start[5:]) + 1
        cards.append(kpi_html("집계 기간", f"{period_label(start, end)} · 마지막 집계 월 {month_label(LAST_MONTH)}",
                              f"{n_months}", "개월",
                              "전기차 전용 브랜드를 모두 고르고 2025년 1~10월·1~12월 또는 2026년 1~10월을 고르면 "
                              "수입 BEV 전체 중 비중이 보여요", slot_number))

    legacy = data[(data["비교_그룹"] == LEGACY) & data["브랜드"].isin(brands) & (data["기간_단위"] == "1~11월 누적")]
    years = [year for year in sorted(legacy["기간_시작"].str[:4].unique()) if start[:4] <= year <= end[:4]]
    if LEGACY in groups and years:
        last = years[-1]
        now = legacy.loc[legacy["기간_시작"].str[:4] == last, "신규등록_대수"].sum()
        before = legacy.loc[legacy["기간_시작"].str[:4] == str(int(last) - 1), "신규등록_대수"]
        delta = (change_delta(now, before.sum(), f"{int(last) - 1}년 1~11월 대비", slot_number, pct)
                 if len(before) and before.sum() else "전년 같은 범위 자료 없음")
        cards.append(kpi_html("기존 수입차 브랜드 BEV", f"{last}년 1~11월 누적 · {legacy['브랜드'].nunique()}개 브랜드",
                              f"{int(now):,}", "대", delta, slot_number))
    else:
        reason = ("비교 그룹에서 고르면 보여요" if LEGACY not in groups else
                  "브랜드에서 기존 수입차 브랜드를 고르면 보여요" if legacy.empty else
                  "기간에 2024년이나 2025년을 넣으면 보여요")
        cards.append(kpi_html("기존 수입차 브랜드 BEV", reason, "—", "",
                              "자료 범위: 2024·2025년 1~11월 누적", slot_number))
    st.markdown(f"<div class='kpi-grid'>{''.join(cards)}</div>", unsafe_allow_html=True)


def group_chart(data, start, end, groups, brands, style):
    """① 두 그룹을 같은 기간(1~11월 누적)으로 비교."""
    rows = data[(data["기간_단위"] == "1~11월 누적") & data["브랜드"].isin(brands) & data["비교_그룹"].isin(groups)]
    years = [year for year in sorted(rows["기간_시작"].str[:4].unique()) if start[:4] <= year <= end[:4]]
    rows = rows[rows["기간_시작"].str[:4].isin(years)]
    if rows.empty:
        return None
    totals = rows.groupby(["비교_그룹", rows["기간_시작"].str[:4]])["신규등록_대수"].sum()
    fig = go.Figure()
    for group in [group for group in GROUP_ORDER if group in groups]:
        values = [totals.get((group, year)) for year in years]
        n_brands = rows.loc[rows["비교_그룹"] == group, "브랜드"].nunique()
        fig.add_bar(x=[f"{year}년 1~11월" for year in years], y=values, name=f"{group} ({n_brands}개)",
                    marker_color=GROUP_COLORS[group], text=[f"{value:,.0f}대" if pd.notna(value) else "" for value in values],
                    textposition="outside", cliponaxis=False,
                    hovertemplate="%{x}<br>" + group + "<br>신규등록 %{y:,.0f}대<extra></extra>")
    fig.update_layout(barmode="group", bargap=0.35)
    fig.update_yaxes(title="BEV 신규등록(대)", tickformat=",")
    return style(fig, 380)


def monthly_chart(data, start, end, brands, style):
    """① 보조: 전기차 전용 브랜드 월별 신규등록(누적 막대)."""
    rows = monthly_scope(data, start, end, brands)
    if rows.empty:
        return None
    months = sorted(rows["기간_시작"].unique())
    dates = pd.to_datetime([f"{month}-01" for month in months])
    fig = go.Figure()
    for brand in rows["브랜드"].drop_duplicates():
        sub = rows[rows["브랜드"] == brand].set_index("기간_시작").reindex(months)
        if sub["신규등록_대수"].notna().sum() == 0:
            continue
        fig.add_bar(x=dates, y=sub["신규등록_대수"], name=brand, marker_color=BRAND_COLORS.get(brand),
                    customdata=[month_label(month) for month in months],
                    hovertemplate="%{customdata}<br>" + brand + " %{y:,.0f}대<extra></extra>")
    fig.update_layout(barmode="stack", bargap=0.15, legend=dict(traceorder="normal"))
    fig.update_yaxes(title="BEV 신규등록(대)", tickformat=",")
    fig.update_xaxes(tickformat="%Y.%m", dtick="M3" if len(months) > 12 else "M1", ticklabelmode="period")
    return style(fig, 360)


def legacy_chart(data, start, end, brands, style):
    """② 기존 수입차 5개 브랜드의 BEV 신규등록."""
    rows = data[(data["비교_그룹"] == LEGACY) & data["브랜드"].isin(brands) & (data["기간_단위"] == "1~11월 누적")]
    rows = rows[rows["기간_시작"].str[:4].between(start[:4], end[:4])]
    if rows.empty:
        return None
    years = sorted(rows["기간_시작"].str[:4].unique())
    order = rows[rows["기간_시작"].str[:4] == years[-1]].sort_values("신규등록_대수", ascending=False)["브랜드"].tolist()
    fig = go.Figure()
    shades = {0: "#9DB7DC", 1: "#2F6DB5"}
    for i, year in enumerate(years):
        sub = rows[rows["기간_시작"].str[:4] == year].set_index("브랜드").reindex(order)
        fig.add_bar(x=order, y=sub["신규등록_대수"], name=f"{year}년 1~11월",
                    marker_color=shades.get(i + 2 - len(years), "#2F6DB5"),
                    text=[f"{value:,.0f}" for value in sub["신규등록_대수"]], textposition="outside", cliponaxis=False,
                    hovertemplate="%{x}<br>" + f"{year}년 1~11월" + "<br>BEV 신규등록 %{y:,.0f}대<extra></extra>")
    fig.update_layout(barmode="group", bargap=0.3)
    fig.update_yaxes(title="BEV 신규등록(대)", tickformat=",")
    return style(fig, 380)


def model_section(data, start, end, brands, models, h):
    """③ 고른 브랜드의 모델별 순위. 모델 자료가 없으면 그 브랜드의 집계 수준을 보여 줘요."""
    rows = data[data["브랜드"].isin(brands) & ~data["모델"].str.startswith("(")]
    rows = rows[(rows["기간_끝"] >= start) & (rows["기간_시작"] <= end)]
    if models:
        rows = rows[rows["모델"].isin(models) | rows["모델"].str.startswith("모델 미확인")]
    for brand in rows["브랜드"].drop_duplicates():
        sub = rows[rows["브랜드"] == brand].copy()
        named = sub[~sub["모델"].str.startswith("모델 미확인")].sort_values("신규등록_대수")
        rest = sub[sub["모델"].str.startswith("모델 미확인")]
        period = period_label(sub["기간_시작"].iloc[0], sub["기간_끝"].iloc[0])
        fig = go.Figure()
        fig.add_bar(y=named["모델"], x=named["신규등록_대수"], orientation="h", name="확인된 모델",
                    marker_color=BRAND_COLORS.get(brand), text=[f"{value:,.0f}대" for value in named["신규등록_대수"]],
                    textposition="outside", cliponaxis=False,
                    hovertemplate=period + "<br>%{y} %{x:,.0f}대<extra></extra>")
        if not rest.empty and not models:
            fig.add_bar(y=["모델 미확인"], x=rest["신규등록_대수"], orientation="h", name="모델 미확인",
                        marker_color="#C7CED8", text=[f"{value:,.0f}대" for value in rest["신규등록_대수"]],
                        textposition="outside", cliponaxis=False,
                        hovertemplate=period + "<br>모델 미확인(브랜드 합계 − 확인 모델) %{x:,.0f}대<extra></extra>")
        fig.update_xaxes(title="BEV 신규등록(대)", tickformat=",", range=[0, sub["신규등록_대수"].max() * 1.25])
        # 아래에서 위로: 모델 미확인(맨 아래) → 적은 모델 → 많은 모델(맨 위)
        fig.update_yaxes(categoryorder="array", categoryarray=["모델 미확인"] + named["모델"].tolist())
        fig.update_layout(barmode="stack")
        st.markdown(f"**{brand}** · {period} · 모델 합 + 모델 미확인 = KAIDA 브랜드 연간 합계")
        key = sub["브랜드_영문"].iloc[0].lower()
        h["show"](h["style"](fig, 110 + 46 * (len(named) + (0 if rest.empty or models else 1)), legend=False),
                  f"ev2_models_{key}")
    without = [brand for brand in brands if brand not in set(rows["브랜드"])]
    if without:
        levels = []
        for brand in without:
            sub = data[data["브랜드"] == brand]
            if (sub["기간_단위"] == "월").any() and sub.loc[sub["기간_단위"] == "월", "신규등록_대수"].notna().any():
                level = "월별 브랜드 합계 (KAIDA 공개 표)"
            else:
                level = "2024·2025년 1~11월 누적 브랜드 BEV 합계 (KAIDA 인용 보도)"
            levels.append({"브랜드": brand, "모델별 자료": "자료 없음", "확인 가능한 집계 수준": level})
        st.caption("선택 기간에 모델별 신규등록 자료가 없는 브랜드")
        st.dataframe(pd.DataFrame(levels), hide_index=True, width="stretch")


def render(h):
    """h: 기존 대시보드의 모양 함수(style, show, section, footnote, slot_number, pct)."""
    data = load()
    start, end, groups, brands, models = sidebar(data)

    st.title("수입 전기차 신규등록")
    st.markdown("<p class='subtitle'>국내에 새로 등록된 수입 배터리 전기차(BEV) · HEV·PHEV·수소차 제외</p>",
                unsafe_allow_html=True)
    st.markdown(f"<div class='filter-line'><span class='filter-chip'>{period_label(start, end)} · "
                f"{', '.join(groups) or '그룹 없음'} · 브랜드 {len(brands)}개</span>"
                "<span class='filter-hint'>왼쪽 위 » 버튼에서 필터 변경</span></div>", unsafe_allow_html=True)
    if not groups or not brands:
        st.info("왼쪽 필터에서 비교 그룹과 브랜드를 하나 이상 골라 주세요.")
        return

    kpis(data, start, end, groups, brands, h)

    h["section"]("① 두 그룹의 신규등록 추이",
                 "두 그룹 모두 자료가 있는 같은 기간(각 해 1~11월 누적)만 비교 · 고른 기간과 겹치는 해만 표시")
    fig = group_chart(data, start, end, groups, brands, h["style"])
    if fig is None:
        st.info("고른 기간에 두 그룹을 같은 범위로 비교할 자료가 없어요. 기간에 2024년이나 2025년을 넣어 보세요.")
    else:
        h["show"](fig, "ev2_groups")
        h["footnote"]("1~11월 누적은 KAIDA 수치를 인용한 보도(파이낸셜뉴스, 2025-12-11) · 전기차 전용 브랜드 값은 KAIDA 공개 월별 합계와 일치")
    if EV_ONLY in groups:
        st.markdown(f"**전기차 전용 브랜드 월별** · {period_label(start, end)} · 기존 수입차 브랜드는 월별 BEV 자료가 없어 빠져요")
        fig = monthly_chart(data, start, end, [b for b in brands if b in set(data.loc[data['비교_그룹'] == EV_ONLY, '브랜드'])],
                            h["style"])
        if fig is not None:
            h["show"](fig, "ev2_monthly")
            h["footnote"]("KAIDA 공개 표에 브랜드가 없는 달(테슬라 2023년 이전 등)과 BYD 2026년 8월 이후(PHEV 포함)는 자료 없음으로 빼요.")

    h["section"]("② 기존 수입차 브랜드의 전기차 신규등록",
                 "BMW·아우디·포르쉐·메르세데스-벤츠·볼보 · 각 해 1~11월 누적 BEV · 공개 자료가 이 범위뿐이에요")
    fig = legacy_chart(data, start, end, brands, h["style"]) if LEGACY in groups else None
    if fig is None:
        st.info("비교 그룹에 ‘기존 수입차 브랜드’를 넣고, 기간에 2024년이나 2025년을 포함하면 보여요.")
    else:
        h["show"](fig, "ev2_legacy")
        h["footnote"]("볼보와 폴스타는 KAIDA에서 별도 브랜드로 집계돼 볼보 값에 폴스타가 들어가지 않아요.")

    h["section"]("③ 브랜드별 전기차 모델 순위",
                 "모델별 신규등록이 공개된 범위만 표시(2025년 연간 BYD·폴스타 일부 모델) · 나머지는 ‘모델 미확인’")
    model_section(data, start, end, brands, models, h)

    h["section"]("출처와 집계 기준")
    st.caption(f"마지막 집계 월: {month_label(LAST_MONTH)} 신규등록(KAIDA 2026년 11월 발표) · 수집일 {COLLECTED}. "
               f"포함 브랜드: 전기차 전용 — 테슬라·폴스타·BYD·지커, 기존 수입차 — BMW·아우디·포르쉐·메르세데스-벤츠·볼보. "
               "수입 전기차 시장 전체가 아니므로 합계는 ‘집계 대상 브랜드 합계’로 적어요. "
               "판매·출고량은 쓰지 않았고, 확인되지 않은 값은 ‘자료 없음’으로 둬요.")
    st.markdown("\n".join([
        "- [KAIDA 통계센터 · 승용 신규등록(브랜드 월별요약)](https://www.kaida.co.kr/ko/statistics/NewRegistList.do)",
        "- [파이낸셜뉴스 · 수입 전기차 브랜드별 1~11월 누적(KAIDA 인용)](https://www.fnnews.com/news/202512111438421876)",
        "- [오토뷰 · 2025년 BYD·폴스타 모델별(KAIDA 인용)](https://v.daum.net/v/06hHM4Kp0t)",
        "- [헤럴드경제 · 수입 BEV 전체 1~10월(KAIDA 인용)](https://mbiz.heraldcorp.com/article/10925767)",
        "- [라이센스뉴스 · 2025년 수입 BEV 전체(KAIDA 인용)](https://www.lcnews.co.kr/news/articleView.html?idxno=120625)",
        f"- [모델 분류 기준과 데이터 범위(data/EV_DATA.md)]({DOC_URL})",
    ]))
    with st.expander("정제 데이터 보기"):
        st.dataframe(data, hide_index=True, width="stretch")
