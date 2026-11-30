from itertools import combinations
from math import sqrt
from statistics import NormalDist

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="통학시간과 대학생활", layout="wide")

# Shin & Kim (2018), Tables 2 and 5. These values are published summaries.
COMMUTE = {
    "거주 형태": [("본가", 2322, 2.40, .878), ("기숙사", 728, 1.48, .967), ("자취·하숙", 442, 1.38, .753)],
    "대학 소재지": [("수도권 대학", 1265, 2.29, .940), ("지방 대학", 2324, 1.96, 1.001)],
    "성별": [("남학생", 1712, 2.02, 1.024), ("여학생", 1877, 2.13, .959)],
}

CONFIG = {"displayModeBar": False}
TEAL = "#58A99E"
GROUP_COLORS = {
    "본가": "#24675F",
    "기숙사": "#4A5694",
    "자취·하숙": "#884829",
    "수도권 대학": "#5B95D6",
    "지방 대학": "#D99D51",
    "남학생": "#55B3A3",
    "여학생": "#AB87D4",
}

st.title("통학이 길면 대학생활은 어떻게 달랐을까?")
st.write(
    "통학이 긴 학생은 학교에 대한 소속감과 만족도(대학 몰입)가 다소 낮았어요. "
    "학교에 대한 소속감과 만족도가 낮을수록 학업중단을 고려하는 의향도 높았어요."
)
st.caption("2011년 국내 대학생 조사 · 신혜숙·김미현(2018)의 논문 집계값")

st.subheader("어떤 학생이 더 오래 통학했을까?")
criteria, groups = st.columns(2)
group_by = criteria.selectbox("집단을 나누는 기준", list(COMMUTE))
options = [group for group, _, _, _ in COMMUTE[group_by]]
selected = groups.multiselect(
    "비교할 집단", options, default=options, key=f"groups_{group_by}",
)
data = pd.DataFrame(COMMUTE[group_by], columns=["집단", "응답자 수", "통학 점수", "표준편차"])
data = data[data["집단"].isin(selected)].sort_values("통학 점수", ascending=False)
st.caption(
    "편도 통학시간을 1~4점으로 바꿔 평균을 냈어요. 점수가 높을수록 통학이 긴 편이에요."
)
with st.expander("통학 점수는 어떻게 매겼나요?"):
    st.markdown(
        "1점 · 30분 미만  \n"
        "2점 · 30분 이상, 1시간 미만  \n"
        "3점 · 1시간 이상, 2시간 미만  \n"
        "4점 · 2시간 이상"
    )
    st.caption("집단의 평균 점수로 실제 평균 통학시간(분)을 구할 수 없어요.")

if data.empty:
    st.info("비교할 집단을 하나 이상 선택하세요.")
else:
    if len(data) > 1:
        first, last = data.iloc[0], data.iloc[-1]
        st.write(
            f"선택한 집단 중 **{first['집단']}**의 통학 점수가 가장 높고 "
            f"**{last['집단']}**이 가장 낮아요."
        )
    group_colors = [GROUP_COLORS[group] for group in data["집단"]]
    commute = go.Figure(go.Bar(
        x=data["통학 점수"].tolist(),
        y=[f"{group} · {count:,}명" for group, count in zip(data["집단"], data["응답자 수"])],
        orientation="h",
        marker_color=group_colors,
        text=[f"{value:.2f}점" for value in data["통학 점수"]],
        textposition="outside",
        textangle=0,
        cliponaxis=False,
        hovertemplate="%{y}<br>평균 통학 점수 %{x:.2f}점<extra></extra>",
    ))
    commute.update_xaxes(
        range=[0, 4.55],
        tickvals=[0, 1, 2, 3, 4],
        ticksuffix="점", fixedrange=True,
    )
    commute.update_yaxes(autorange="reversed", fixedrange=True, automargin=True, showgrid=False)
    commute.update_layout(height=100 + 44 * len(data), margin=dict(l=0, r=16, t=10, b=10))
    if group_by == "거주 형태":
        scores, composition = st.columns([1.2, 1])
        scores.markdown("**거주 형태별 평균 통학 점수**")
        scores.plotly_chart(commute, width="stretch", config=CONFIG)

        residence = go.Figure(go.Pie(
            labels=data["집단"].tolist(),
            values=data["응답자 수"].tolist(),
            hole=.48,
            sort=False,
            marker=dict(colors=group_colors),
            textinfo="label+percent",
            textposition="inside",
            insidetextorientation="horizontal",
            insidetextfont=dict(color="white"),
            hovertemplate="%{label}<br>%{value:,}명 (%{percent:.1%})<extra></extra>",
        ))
        residence.update_layout(height=235, showlegend=False, margin=dict(l=0, r=0, t=6, b=6))
        composition.markdown("**거주 형태별 응답자 비율**")
        composition.plotly_chart(residence, width="stretch", config=CONFIG)
        composition.caption(f"선택한 거주 형태의 응답자 {data['응답자 수'].sum():,}명 기준")
    else:
        st.plotly_chart(commute, width="stretch", config=CONFIG)

st.divider()
st.subheader("어떤 집단 사이에서 통학 격차가 가장 컸을까?")
criterion_options = ["전체", *COMMUTE]
criterion = st.radio("비교 기준", criterion_options, horizontal=True, key="commute_gap_criterion")
all_pairs = [(group, first, second)
             for group, entries in COMMUTE.items()
             for first, second in combinations(entries, 2)]
# Bonferroni-adjusted normal approximation across all five comparisons.
critical = NormalDist().inv_cdf(1 - .05 / (2 * len(all_pairs)))
comparisons = []
for group, first, second in all_pairs:
    if criterion != "전체" and group != criterion:
        continue
    higher, lower = sorted((first, second), key=lambda entry: entry[2], reverse=True)
    high_name, high_count, high_score, high_sd = higher
    low_name, low_count, low_score, low_sd = lower
    gap = high_score - low_score
    margin = critical * sqrt(high_sd**2 / high_count + low_sd**2 / low_count)
    comparisons.append((f"{high_name} − {low_name}", gap, margin))

comparisons.sort(key=lambda entry: entry[1], reverse=True)
labels, gaps, margins = map(list, zip(*comparisons))
outside_zero = sum(gap - margin > 0 for gap, margin in zip(gaps, margins))
summary = f"가장 큰 격차는 **{labels[0]}**의 **{gaps[0]:.2f}점**이에요."
if outside_zero < len(gaps):
    summary += " 일부 조합은 추정 범위에 0이 포함돼 차이가 있다고 단정하기 어려워요."
st.write(summary)

intervals = go.Figure(go.Scatter(
    x=gaps, y=labels, mode="markers+text",
    text=[f"{gap:.2f}점" for gap in gaps], textposition="top center", cliponaxis=False,
    marker=dict(size=11, color=TEAL),
    error_x=dict(type="data", array=margins, color="#8895A5", thickness=2, width=4),
    customdata=[[gap - margin, gap + margin] for gap, margin in zip(gaps, margins)],
    hovertemplate="%{y}<br>차이 %{x:.2f}점<br>추정 범위 %{customdata[0]:.2f}~%{customdata[1]:.2f}점<extra></extra>",
))
intervals.add_vline(x=0, line_dash="dot", line_color="#8895A5", layer="below")
intervals.update_xaxes(
    title="평균 통학 점수 차이", range=[-.18, 1.28], ticksuffix="점", fixedrange=True,
)
intervals.update_yaxes(
    autorange="reversed", automargin=True, fixedrange=True, showgrid=False,
)
intervals.update_layout(height=max(185, 48 * len(labels) + 85), margin=dict(l=8, r=18, t=18, b=8))
st.plotly_chart(intervals, width="stretch", config=CONFIG)
st.caption("점은 평균 차이, 가로선은 그 차이의 추정 범위예요. 0은 두 집단의 평균 차이가 없다는 뜻이에요.")
with st.expander("추정 범위는 어떻게 계산했나요?"):
    st.write(
        "논문 표 2의 평균, 표준편차, 응답자 수로 평균 차이의 근사 신뢰구간을 계산했어요. "
        "다섯 조합을 동시에 비교하는 점을 반영했어요(전체 95% 기준, 본페로니 보정). "
        "집단 내 관측의 독립을 가정한 계산이라 조사 설계나 통제변수는 반영하지 않았어요."
    )

st.divider()
st.subheader("학교에 대한 소속감과 만족도는 어떤 역할을 했을까?")
st.write(
    "논문의 분석 모형에서는 통학시간과 학업중단 의사의 관계를 두 경로로 나눴어요. "
    "**대학 몰입을 거치는 경로**와 **직접 경로**의 추정치는 비슷했어요."
)
effects = go.Figure(go.Bar(
    x=[.052, .049], y=["대학 몰입을 거치는 경로", "직접 경로"], orientation="h",
    marker_color=[TEAL, "#8A9AAC"], text=["0.052", "0.049"],
    textposition="outside", cliponaxis=False,
    hovertemplate="%{y}<br>표준화 계수 %{x:.3f}<extra></extra>",
))
effects.update_xaxes(title="표준화 계수", range=[0, .066], tickformat=".2f", fixedrange=True)
effects.update_yaxes(autorange="reversed", fixedrange=True, automargin=True)
effects.update_layout(height=165, margin=dict(l=0, r=20, t=8, b=0))
st.plotly_chart(effects, width="stretch", config=CONFIG)
st.caption("위 수치는 논문 표 5의 전체 표본 추정치예요. 조사에서 관찰한 관계를 모형으로 나눈 결과예요.")

with st.expander("용어와 데이터 출처"):
    st.markdown(
        "**대학 몰입**은 학교에 대한 소속감, 적응, 만족도 등을 묶은 지표예요.  \n"
        "**학업중단 의사**는 자퇴, 휴학(군입대 제외), 학교를 옮길 의향을 묻는 지표예요."
    )
    st.markdown(
        "신혜숙·김미현(2018), 표 2·5 · 한국교육종단연구2005, 2011년 7차 자료  \n"
        "[논문 보기](https://doi.org/10.22327/kei.2018.36.1.025)"
    )
