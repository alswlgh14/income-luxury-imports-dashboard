import json
from pathlib import Path
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import streamlit as st

st.set_page_config(page_title="동네의 모습과 밤의 두려움", layout="wide")
ITEMS = ["쓰레기와 지저분함", "어둡고 후미진 곳", "방치된 차와 빈 건물", "기초 질서 위반", "무리 지어 다니는 불량 청소년", "큰소리로 다투는 사람"]
FEAR = ["전혀 그렇지 않다", "그렇지 않은 편", "보통", "그런 편", "매우 그렇다"]
COLORS = ["#627f90", "#a3b8be", "#e6dfd2", "#e2ad79", "#b65740"]
raw = pd.read_csv(Path(__file__).with_name("counts.csv"))
st.title("동네가 지저분하다고 느끼면 밤길이 더 두려울까?")
st.caption("2016년 전국범죄피해조사와 서울시 5대 범죄 발생 통계를 한 화면에서 살펴봅니다.")
st.info("설문은 전국 응답 기준입니다. 설문 집계에는 자치구 정보가 없어 지도에서 구를 바꿔도 두려움 응답률은 바뀌지 않습니다.")

seoul = json.loads(Path(__file__).with_name("seoul_crime.geojson").read_text(encoding="utf-8"))
crime = pd.DataFrame({
    feature["properties"]["name"]: feature["properties"]["counts"]
    for feature in seoul["features"]
}).rename_axis("연도")
crime.index = crime.index.astype(int)
crime = crime.sort_index()

year = 2016
current = crime.loc[year]
map_panel, survey_panel = st.columns(2, gap="large")
with map_panel:
    st.subheader("서울 자치구별 5대 범죄")
    district = st.selectbox("발생 건수를 볼 자치구", sorted(crime.columns))
    st.metric(f"{district} 발생 건수", f"{current[district]:,}건")
    crime_map = go.Figure(go.Choroplethmap(
        geojson=seoul, featureidkey="properties.name",
        locations=current.index.tolist(), z=current.tolist(), zmin=0, zmax=current.max(),
        colorscale=[[0, "#FFF1CF"], [.35, "#EFBF68"], [.7, "#D8784C"], [1, "#922B37"]],
        marker=dict(line=dict(color="#5A433D", width=1)),
        colorbar=dict(title="건", thickness=12, len=.67),
        hovertemplate="%{location}<br>5대 범죄 %{z:,}건<extra></extra>",
    ))
    crime_map.update_layout(
        map=dict(style="white-bg", center=dict(lat=37.552, lon=126.989), zoom=9.35),
        height=360, margin=dict(l=0, r=0, t=0, b=0),
    )
    st.plotly_chart(crime_map, width="stretch", config={"displayModeBar": False})
    st.caption(f"서울 25개 구 합계 {current.sum():,}건 · 색이 진할수록 발생 건수가 많습니다. 인구를 보정하지 않은 건수입니다.")

with survey_panel:
    st.subheader("동네 환경 인식과 두려움")
    item = st.selectbox("동네 환경 문항", ITEMS)
    fear = st.radio("두려움 상황", ["밤에 혼자 골목길을 걸을 때", "밤에 혼자 집에 있을 때"])
    ftype = 2 if "골목길" in fear else 1
    data = raw[raw.fear_type.eq(ftype)].copy()
    data["환경"] = data.item.map(dict(enumerate(ITEMS, 1)))
    data["환경 응답"] = data.environment.map({1:"동의하지 않음",2:"동의하지 않음",3:"보통",4:"동의함",5:"동의함"})
    data["두려움 응답"] = data.fear.map(dict(enumerate(FEAR, 1)))
    data["두려움"] = data["count"].where(data.fear.ge(4), 0)
    selected = data[data.item.eq(ITEMS.index(item)+1)]
    tot = int(selected["count"].sum())
    agree = selected[selected.environment.ge(4)]
    disagree = selected[selected.environment.le(2)]
    def rate(frame):
        return frame["두려움"].sum()/frame["count"].sum()
    agree_metric, disagree_metric = st.columns(2)
    agree_metric.metric("환경 문항에 동의한 집단", f"{rate(agree):.1%}")
    disagree_metric.metric("환경 문항에 동의하지 않은 집단", f"{rate(disagree):.1%}")
    st.caption(f"응답자 {tot:,}명 · 위 수치는 선택한 상황이 두렵다고 답한 비율입니다.")
    dist = selected.groupby(["환경 응답","두려움 응답","fear"], as_index=False)["count"].sum()
    dist["total"] = dist.groupby("환경 응답")["count"].transform("sum")
    dist["비율"] = dist["count"] / dist.total * 100
    fig2 = px.bar(dist, x="환경 응답", y="비율", color="두려움 응답",
                  category_orders={"환경 응답":["동의하지 않음","보통","동의함"], "두려움 응답":FEAR},
                  color_discrete_sequence=COLORS,
                  labels={"환경 응답":item+" 인식", "비율":"응답자 비율 (%)", "두려움 응답":"두려움 정도"},
                  hover_data={"count":":,d","비율":":.1f"})
    fig2.update_layout(height=300, margin=dict(l=8, r=8, t=12, b=8), barmode="stack", legend=dict(orientation="h",y=-0.32))
    st.plotly_chart(fig2, width="stretch")

st.divider()
detail_panel, left = st.columns(2, gap="large")
with detail_panel:
    st.markdown(f"**{district} 연도별 발생 건수**")
    trend = go.Figure(go.Scatter(
        x=crime.index.tolist(), y=crime[district].tolist(),
        mode="lines+markers", line=dict(color="#B65740"),
        hovertemplate="%{x}년 · %{y:,}건<extra></extra>",
    ))
    trend.add_vline(x=year, line_dash="dot", line_color="#828A90")
    trend.update_xaxes(tickformat="d")
    trend.update_yaxes(rangemode="tozero", tickformat=",d")
    trend.update_layout(height=230, margin=dict(l=8, r=8, t=8, b=8))
    st.plotly_chart(trend, width="stretch", config={"displayModeBar": False})
with left:
    st.subheader("어떤 동네 환경을 느꼈을까?")
    grouped = data.groupby(["환경", "environment"], as_index=False)["count"].sum()
    grouped["positive"] = grouped["count"].where(grouped.environment.ge(4), 0)
    grouped = grouped.groupby("환경", as_index=False)[["count", "positive"]].sum()
    grouped["비율"] = grouped.positive / grouped["count"] * 100
    fig1 = px.bar(grouped, x="비율", y="환경", orientation="h", text_auto=".1f",
                  labels={"비율":"동의한 응답자 비율 (%)", "환경":""}, color_discrete_sequence=["#75919a"],
                  category_orders={"환경":ITEMS[::-1]})
    st.plotly_chart(fig1, width="stretch")

st.caption("두려움 비율은 ‘그런 편’과 ‘매우 그렇다’ 응답을 합산했으며 표본 가중치는 적용하지 않았습니다.")
st.markdown("[자료 출처: 한국형사·법무정책연구원, 전국범죄피해조사 2016](https://www.kicj.re.kr/board.es?act=view&bid=0062&list_no=14757&mid=a10905000000)")


st.markdown(
    "[서울시 5대 범죄 발생현황](https://data.seoul.go.kr/dataList/OA-759/S/1/datasetView.do)"
    " · [2014~2023년 집계 수록 표 3](https://www.kres.or.kr/updata/ndata/aanna12025093008443340.pdf#page=237)"
    " · [자치구 경계: 통계청 2013, seoul-maps](https://github.com/southkorea/seoul-maps)"
)
