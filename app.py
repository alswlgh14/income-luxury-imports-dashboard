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
st.caption("동네의 모습과 밤의 두려움  /  2016 개인 설문과 2024 지역 통계")
st.title("동네가 지저분하다고 느끼면 밤길이 더 두려울까?")
st.write("동네 환경을 어떻게 느끼는지에 따라 혼자 있을 때의 두려움이 달라지는지 살펴봅니다.")
st.header("1. 동네 환경과 밤길 두려움 · 2016년")
st.caption("아래는 개인의 설문 응답을 분석한 결과입니다. 2024년 지역 통계와 직접 연결하지 않습니다.")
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
st.header("2. 지역의 범죄율과 밤길 안전 인식 · 2024년")
st.write("같은 해의 시도별 범죄율과 밤길 안전 응답률을 한 행에서 비교해요.")
st.caption("범죄율: 인구 10만 명당 발생건수 · 밤길 안전: 매우 안전 또는 비교적 안전하다고 응답한 비율")
regions = pd.read_csv(Path(__file__).with_name("regional_2024.csv"))
chosen = st.multiselect("비교할 시도", regions["지역"].tolist(), default=regions["지역"].tolist())
subset = regions[regions["지역"].isin(chosen)]
if subset.empty:
    st.info("시도를 하나 이상 선택하면 지역별 결과가 표시됩니다.")
else:
    x,y,z=st.columns(3)
    x.metric("선택한 시도", f"{len(subset)}곳")
    y.metric("선택 시도 평균 범죄율", f"{subset['범죄율_10만명당'].mean():,.1f}건")
    z.metric("선택 시도 평균 야간 안전도", f"{subset['야간안전_퍼센트'].mean():.1f}%")
    st.caption("선택 시도 평균은 각 시도를 동일한 비중으로 계산한 평균이며, 인구 가중 전국 평균이 아닙니다.")
    order_options = {
        "범죄율 높은 순": "범죄율_10만명당",
        "밤길 안전 응답률 낮은 순": "야간안전_퍼센트",
    }
    order = st.selectbox("시도 정렬", list(order_options), key="regional_heatmap_order")
    ranked = subset.sort_values(order_options[order], ascending=order != "범죄율 높은 순")
    st.caption("주황색이 뚜렷할수록 범죄율이 높고, 청록색이 뚜렷할수록 밤길이 안전하다는 응답이 많아요. 각 열의 색 범위는 전체 17개 시도 기준으로 고정돼요.")

    regional_heatmap = go.Figure()
    for column, label, color, number_format, unit in [
        ("범죄율_10만명당", "범죄율<br>인구 10만 명당", "#9E4C31", ",.1f", "건"),
        ("야간안전_퍼센트", "밤길 안전<br>응답 비율", "#187169", ".1f", "%"),
    ]:
        regional_heatmap.add_trace(go.Heatmap(
            x=[label], y=ranked["지역"].tolist(),
            z=[[value] for value in ranked[column]],
            zmin=regions[column].min(), zmax=regions[column].max(),
            colorscale=[[0, "#293643"], [1, color]], showscale=False,
            texttemplate="%{z:" + number_format + "}" + unit,
            textfont=dict(color="white"), xgap=4, ygap=3,
            hovertemplate="%{y}<br>%{x}: %{z:" + number_format + "}" + unit + "<extra></extra>",
        ))
    regional_heatmap.update_xaxes(side="top", type="category", automargin=True)
    regional_heatmap.update_yaxes(autorange="reversed", type="category", automargin=True)
    regional_heatmap.update_layout(height=max(180, 27 * len(ranked) + 80),
                                   margin=dict(l=12, r=12, t=12, b=10))
    st.plotly_chart(regional_heatmap, width="stretch")
    with st.expander("선택 지역의 수치 보기"):
        st.dataframe(subset, hide_index=True, width="stretch")
st.caption("시도별 범죄율은 공소청 범죄분석통계, 추계인구를 바탕으로 한 전체 범죄 발생건수입니다. 야간 안전도는 13세 이상 응답자의 설문 추정치입니다. 범죄 유형·발생 장소가 밤길과 일치하지 않으며, 주민 인식과 사건 발생 지역의 인구가 반드시 같지 않습니다. 지역 간 상관관계는 개인에 대한 인과관계를 뜻하지 않습니다.")
st.markdown("[시도별 범죄율 출처](https://www.index.go.kr/unity/potal/eNara/sub/showStblGams3.do?freq=Y&idx_cd=F0226&period=N&stts_cd=F022601) · [야간보행 안전도 원 통계표](https://gsis.kwdi.re.kr/statHtml/statHtml.do?conn_path=I2&orgId=338&tblId=DT_1LIA022) · [야간보행 안전도 재인용 자료](https://www.ii.re.kr/storage/report/BB0000040231.pdf)")
