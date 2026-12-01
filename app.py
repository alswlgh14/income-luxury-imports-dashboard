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
st.caption("동네의 모습과 밤의 두려움  /  2016 개인 설문과 서울 자치구 범죄 통계")
st.title("동네가 지저분하다고 느끼면 밤길이 더 두려울까?")
st.write("동네 환경을 어떻게 느끼는지에 따라 혼자 있을 때의 두려움이 달라지는지 살펴봅니다.")
st.header("1. 동네 환경과 밤길 두려움 · 2016년")
st.caption("아래는 개인의 설문 응답을 분석한 결과입니다. 아래 지도에는 서울 자치구별 범죄 발생 건수를 표시합니다.")
a,b = st.columns(2)
item = a.selectbox("동네 환경", ITEMS)
fear = b.radio("두려움을 느끼는 상황", ["밤에 혼자 골목길을 걸을 때", "밤에 혼자 집에 있을 때"], horizontal=True)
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
m1,m2,m3=st.columns(3)
m1.metric("분석 응답자", f"{tot:,}명")
m2.metric("동네 환경에 동의한 집단의 두려움", f"{rate(agree):.1%}")
m3.metric("동의하지 않은 집단의 두려움", f"{rate(disagree):.1%}")
st.caption("두려움은 선택한 상황에서 ‘그런 편’과 ‘매우 그렇다’고 응답한 비율입니다.")

left, right = st.columns(2)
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
with right:
    st.subheader("환경 인식별 두려움 응답 분포")
    dist = selected.groupby(["환경 응답","두려움 응답","fear"], as_index=False)["count"].sum()
    dist["total"] = dist.groupby("환경 응답")["count"].transform("sum")
    dist["비율"] = dist["count"] / dist.total * 100
    fig2 = px.bar(dist, x="환경 응답", y="비율", color="두려움 응답",
                  category_orders={"환경 응답":["동의하지 않음","보통","동의함"], "두려움 응답":FEAR},
                  color_discrete_sequence=COLORS,
                  labels={"환경 응답":item+" 인식", "비율":"응답자 비율 (%)", "두려움 응답":"두려움 정도"},
                  hover_data={"count":True,"비율":":.1f"})
    fig2.update_layout(barmode="stack", legend=dict(orientation="h",y=-0.3))
    st.plotly_chart(fig2, width="stretch")
st.subheader("동네 환경 인식별 두려움 히트맵")
st.caption("각 칸은 해당 환경 응답 집단에서 두렵다고 답한 비율이에요. 색 범위는 두 상황 모두 0~50%로 고정했어요.")
responses = ["동의하지 않음", "보통", "동의함"]
summary = data.groupby(["환경", "환경 응답"])[["count", "두려움"]].sum()
counts = summary["count"].unstack().reindex(index=ITEMS, columns=responses)
fear_counts = summary["두려움"].unstack().reindex(index=ITEMS, columns=responses)
percentages = 100 * fear_counts.div(counts.where(counts.gt(0)))

survey_heatmap = go.Figure(go.Heatmap(
    x=responses, y=ITEMS, z=percentages.values.tolist(),
    customdata=counts.values.tolist(),
    zmin=0, zmax=50, colorscale=[[0, "#263643"], [1, "#A34E31"]],
    texttemplate="%{z:.1f}%", textfont=dict(color="white"),
    colorbar=dict(title="두려움", ticksuffix="%"),
    xgap=3, ygap=3, hoverongaps=False,
    hovertemplate="%{y} · %{x}<br>두려움 %{z:.1f}%<br>응답자 %{customdata:,}명<extra></extra>",
))
survey_heatmap.update_yaxes(autorange="reversed", automargin=True)
survey_heatmap.update_layout(height=325, margin=dict(l=12, r=12, t=10, b=12))
st.plotly_chart(survey_heatmap, width="stretch")
st.caption("2016년 조사 응답자의 주관적인 환경 인식과 두려움입니다. 비율은 표본 가중치를 적용하지 않았으며 인과관계를 뜻하지 않습니다. 동네 환경에 동의한 비율은 두려움 상황 선택과 관계없이 동일합니다.")
st.markdown("[자료 출처: 한국형사·법무정책연구원, 전국범죄피해조사 2016](https://www.kicj.re.kr/board.es?act=view&bid=0062&list_no=14757&mid=a10905000000)")


st.divider()
st.header("2. 서울 25개 자치구의 5대 범죄 발생 건수")
st.caption("색이 진할수록 발생 건수가 많아요. 연도를 바꿔도 범례의 색 범위는 같아요.")
seoul = json.loads(Path(__file__).with_name("seoul_crime.geojson").read_text(encoding="utf-8"))
crime = pd.DataFrame({
    feature["properties"]["name"]: feature["properties"]["counts"]
    for feature in seoul["features"]
}).rename_axis("연도")
crime.index = crime.index.astype(int)
crime = crime.sort_index()

year_control, district_control = st.columns(2)
year = year_control.select_slider("범죄 통계 연도", options=crime.index.tolist(), value=2023)
district = district_control.selectbox("상세 추이를 볼 자치구", sorted(crime.columns))
current = crime.loc[year]
map_panel, detail_panel = st.columns([2.3, 1])
with map_panel:
    crime_map = go.Figure(go.Choroplethmap(
        geojson=seoul, featureidkey="properties.name",
        locations=current.index.tolist(), z=current.tolist(), zmin=0, zmax=crime.max().max(),
        colorscale=[[0, "#FFF1CF"], [.35, "#EFBF68"], [.7, "#D8784C"], [1, "#922B37"]],
        marker=dict(line=dict(color="#5A433D", width=1)),
        colorbar=dict(title="건", thickness=12, len=.67),
        hovertemplate="%{location}<br>5대 범죄 %{z:,}건<extra></extra>",
    ))
    crime_map.update_layout(
        map=dict(style="white-bg", center=dict(lat=37.552, lon=126.989), zoom=9.35),
        height=490, margin=dict(l=0, r=0, t=0, b=0),
    )
    st.plotly_chart(crime_map, width="stretch", config={"displayModeBar": False})
with detail_panel:
    st.metric(f"{year}년 {district} 5대 범죄", f"{current[district]:,}건")
    st.metric(f"{year}년 서울 25개 구 합계", f"{current.sum():,}건")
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
st.caption("지도는 인구를 보정하지 않은 발생 건수예요. 위의 전국 설문 집계에는 자치구 정보가 없어, 지도의 각 구에 두려움 응답을 연결할 수 없어요.")
st.markdown(
    "[서울시 5대 범죄 발생현황](https://data.seoul.go.kr/dataList/OA-759/S/1/datasetView.do)"
    " · [2014~2023년 집계 수록 표 3](https://www.kres.or.kr/updata/ndata/aanna12025093008443340.pdf#page=237)"
    " · [자치구 경계: 통계청 2013, seoul-maps](https://github.com/southkorea/seoul-maps)"
)
