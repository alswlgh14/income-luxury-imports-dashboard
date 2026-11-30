import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="통학시간과 대학생활", layout="wide")

# Shin & Kim (2018), Tables 2–5. These values are published summaries.
COMMUTE = {
    "거주 형태": [("본가", 2322, 2.40), ("기숙사", 728, 1.48), ("자취·하숙", 442, 1.38)],
    "대학 소재지": [("수도권 대학", 1265, 2.29), ("지방 대학", 2324, 1.96)],
    "성별": [("남학생", 1712, 2.02), ("여학생", 1877, 2.13)],
}
VARIABLES = ["통학시간", "가구소득", "대학 몰입", "학업중단 의사"]
CORRELATIONS = pd.DataFrame(
    [[1.000, -.057, -.092, .089],
     [-.057, 1.000, .035, .026],
     [-.092, .035, 1.000, -.464],
     [.089, .026, -.464, 1.000]],
    columns=VARIABLES, index=VARIABLES,
)

CONFIG = {"displayModeBar": False}
TEAL = "#58A99E"
AMBER = "#D89B62"

st.title("통학이 길면 대학생활은 어떻게 달랐을까?")
st.write(
    "통학이 긴 학생은 학교에 대한 소속감과 만족도(대학 몰입)가 다소 낮았어요. "
    "학교에 대한 소속감과 만족도가 낮을수록 학업중단을 고려하는 의향도 높았어요."
)
st.caption("2011년 국내 대학생 조사 · 신혜숙·김미현(2018)의 논문 집계값")

st.subheader("어떤 학생이 더 오래 통학했을까?")
criteria, groups = st.columns(2)
group_by = criteria.selectbox("집단을 나누는 기준", list(COMMUTE))
options = [group for group, _, _ in COMMUTE[group_by]]
selected = groups.multiselect(
    "비교할 집단", options, default=options, key=f"groups_{group_by}",
)
data = pd.DataFrame(COMMUTE[group_by], columns=["집단", "응답자 수", "통학 점수"])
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
    plot_data = dict(
        x=data["통학 점수"].tolist(),
        y=[f"{group} · {count:,}명" for group, count in zip(data["집단"], data["응답자 수"])],
        text=[f"{value:.2f}점" for value in data["통학 점수"]],
        cliponaxis=False,
        hovertemplate="%{y}<br>평균 통학 점수 %{x:.2f}점<extra></extra>",
    )
    by_residence = group_by == "거주 형태"
    if by_residence:
        colors = {"본가": "#24675F", "기숙사": "#4A5694", "자취·하숙": "#884829"}
        residence_colors = [colors[group] for group in data["집단"]]
        commute = go.Figure(go.Bar(
            **plot_data, orientation="h", marker_color=residence_colors,
            textposition="outside", textangle=0,
        ))
    else:
        commute = go.Figure(go.Scatter(
            **plot_data, mode="markers+text", textposition="middle right",
            marker=dict(size=13, color=TEAL),
        ))
    commute.update_xaxes(
        range=[0 if by_residence else 0.75, 4.55],
        tickvals=[0, 1, 2, 3, 4] if by_residence else [1, 2, 3, 4],
        ticksuffix="점", fixedrange=True,
    )
    commute.update_yaxes(autorange="reversed", fixedrange=True, automargin=True, showgrid=False)
    commute.update_layout(height=100 + 44 * len(data), margin=dict(l=0, r=16, t=10, b=10))
    if by_residence:
        scores, composition = st.columns([1.2, 1])
        scores.markdown("**거주 형태별 평균 통학 점수**")
        scores.plotly_chart(commute, width="stretch", config=CONFIG)

        residence = go.Figure(go.Pie(
            labels=data["집단"].tolist(),
            values=data["응답자 수"].tolist(),
            hole=.48,
            sort=False,
            marker=dict(colors=residence_colors),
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
st.subheader("긴 통학은 대학생활과 어떤 관계가 있었을까?")
st.caption("논문 전체 표본의 상관관계 · 위에서 고른 집단과 관계없이 전체 학생을 기준으로 보여줘요.")
focal = st.selectbox("어떤 항목을 기준으로 볼까요?", VARIABLES)
corr = CORRELATIONS[focal].drop(focal)
if focal == "통학시간":
    st.write("통학시간이 길수록 **대학 몰입이 낮고**, **학업중단 의사가 높은** 경향이 있었어요. 두 관계 모두 약했어요.")
else:
    strongest = corr.abs().idxmax()
    r = corr[strongest]
    st.write(
        f"비교한 항목 중 **{strongest}**과의 상관계수 절댓값이 가장 커요 "
        f"({r:+.3f}). 두 항목은 {'같은' if r > 0 else '반대'} 방향으로 움직이는 경향이 있었어요."
    )

bars = go.Figure(go.Bar(
    x=corr.tolist(), y=corr.index.tolist(), orientation="h",
    marker_color=[TEAL if value >= 0 else AMBER for value in corr],
    text=[f"{value:+.3f}" for value in corr], textposition="outside", cliponaxis=False,
    hovertemplate="%{y}<br>상관계수 %{x:.3f}<extra></extra>",
))
bars.update_xaxes(title="상관계수", range=[-.60, .60], zeroline=False, fixedrange=True)
bars.add_vline(x=0, line_color="#8794A3", line_width=1)
bars.update_yaxes(autorange="reversed", fixedrange=True, automargin=True)
bars.update_layout(height=220, margin=dict(l=0, r=20, t=6, b=0))
st.plotly_chart(bars, width="stretch", config=CONFIG)
st.caption("0에 가까울수록 관계가 약해요. 왼쪽 막대는 두 항목이 반대 방향, 오른쪽은 같은 방향으로 움직이는 경향을 뜻해요.")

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
        "신혜숙·김미현(2018), 표 2·3·5 · 한국교육종단연구2005, 2011년 7차 자료  \n"
        "[논문 보기](https://doi.org/10.22327/kei.2018.36.1.025)"
    )
