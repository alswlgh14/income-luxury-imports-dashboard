import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

st.set_page_config(page_title="통학시간과 대학생활", layout="wide")

# Shin & Kim (2018), Tables 1, 2 and 5. These values are published summaries.
COMMUTE = {
    "거주 형태": [("본가", 2322, 2.40), ("기숙사", 728, 1.48), ("자취·하숙", 442, 1.38)],
    "대학 소재지": [("수도권 대학", 1265, 2.29), ("지방 대학", 2324, 1.96)],
    "성별": [("남학생", 1712, 2.02), ("여학생", 1877, 2.13)],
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
st.subheader("학생들이 답한 대학생활 점수")
st.caption("논문 전체 조사 결과 · 위의 집단 선택과 관계없이 전체 응답자의 평균을 보여줘요.")

averages = [
    ("대학 몰입", 3.38, 5, "학교에 대한 소속감·적응·만족도 등 8문항", TEAL),
    ("학업중단 의사", 1.92, 4, "자퇴·휴학·학교 변경 의향 3문항", "#8A9AAC"),
]
overview = make_subplots(
    rows=2, cols=1, vertical_spacing=.30,
    subplot_titles=[f"{label} · 평균 {score:.2f}점 / {maximum}점"
                    for label, score, maximum, _, _ in averages],
)
for row, (label, score, maximum, description, color) in enumerate(averages, start=1):
    overview.add_scatter(
        x=[1, maximum], y=[0, 0], mode="lines",
        line=dict(color="#8794A3", width=4), hoverinfo="skip", row=row, col=1,
    )
    overview.add_scatter(
        x=[score], y=[0], mode="markers", name=label,
        marker=dict(size=15, color=color),
        hovertemplate=f"{description}<br>평균 %{{x:.2f}}점 / {maximum}점<extra></extra>",
        row=row, col=1,
    )
    overview.update_xaxes(
        range=[.88, maximum + .12], tickvals=list(range(1, maximum + 1)),
        ticksuffix="점", showgrid=False, fixedrange=True, row=row, col=1,
    )
    overview.update_yaxes(visible=False, range=[-.4, .4], fixedrange=True, row=row, col=1)
overview.update_annotations(x=0, xanchor="left", font_size=15)
overview.update_layout(height=220, showlegend=False, margin=dict(l=8, r=18, t=35, b=15))
st.plotly_chart(overview, width="stretch", config=CONFIG)
st.caption("대학 몰입은 소속감·적응·만족도 등 8문항, 학업중단 의사는 자퇴·휴학·학교 변경 의향 3문항의 평균이에요.")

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
        "신혜숙·김미현(2018), 표 1·2·5 · 한국교육종단연구2005, 2011년 7차 자료  \n"
        "[논문 보기](https://doi.org/10.22327/kei.2018.36.1.025)"
    )
