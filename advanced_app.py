import streamlit as st      # 가져오기 Streamlit library
import pandas as pd         # 데이터 처리를 위한 pandas 가져오기
import plotly.express as px # 시각화를 위한 Plotly Express 가져오기
from pathlib import Path    # 파일 경로 처리를 위한 pathlib 가져오기

# 설정: Streamlit page
st.set_page_config(
    page_title="Data Dashboard (Advanced)",  # 브라우저 탭 제목
    layout="wide"                            # 와이드 레이아웃 사용
)

# 메인 페이지 제목 표시
st.title("Data Dashboard (Advanced)")

# 짧은 설명 표시
st.write("Python streamlit 예시. 월별 추이·지역 비교와 지역×카테고리 히트맵을 추가한 확장 버전.")

# 성능 향상을 위해 로드한 데이터 캐싱
@st.cache_data
def load_data():
    # CSV 파일 읽기 (실행 위치와 관계없이 이 스크립트와 같은 폴더에서 찾음)
    df = pd.read_csv(Path(__file__).parent / "sample_data.csv")

    # 날짜 컬럼을 datetime 형식으로 변환
    df["date"] = pd.to_datetime(df["date"])

    # 처리된 DataFrame
    return df

# 데이터셋 로드
df = load_data()

# 섹션 제목 표시
st.subheader("Data Preview")

# 상위 20개 행 표시: DataFrame
st.dataframe(
    df.head(20),
    width="stretch",  
	# 테이블을 페이지 너비에 맞춤
    hide_index=True            
	# 행 인덱스 숨김
)

# 필터 옵션용 고유값 추출
regions = sorted(df["region"].dropna().unique())
categories = sorted(df["category"].dropna().unique())

# 위험 등급은 낮은 순서대로 정렬 (데이터에 존재하는 값만 사용)
level_order = ["Low", "Medium", "High", "Very High"]
levels = [lv for lv in level_order if lv in df["risk_level"].unique()]
# 정해진 순서에 없는 등급이 있으면 뒤에 추가
levels += sorted(set(df["risk_level"].dropna().unique()) - set(levels))

# 사용 가능한 날짜 범위 추출
min_date = df["date"].min().date()
max_date = df["date"].max().date()

# 모든 필터값을 기본값으로 초기화
def reset_filters():
    st.session_state["region_filter"] = regions
    st.session_state["category_filter"] = categories
    st.session_state["level_filter"] = levels
    st.session_state["score_filter"] = (0, 100)
    st.session_state["date_filter"] = (min_date, max_date)

# 앱 최초 실행 시 필터 초기화
if "region_filter" not in st.session_state:
    reset_filters()
    
# 인터랙티브 필터용 사이드바 생성
with st.sidebar:
    # 필터 섹션 제목 표시
    st.header("Filters")

    # 모든 필터를 기본값으로 초기화
    if st.button("Reset filters"):
        reset_filters()
        st.rerun()

    # 지역 한 개 이상 선택
    selected_regions = st.multiselect(
        "Region",
        options=regions,
        key="region_filter"
    )

    # 카테고리 한 개 이상 선택
    selected_categories = st.multiselect(
        "Category",
        options=categories,
        key="category_filter"
    )

    # 위험 등급 한 개 이상 선택
    selected_levels = st.multiselect(
        "Risk level",
        options=levels,
        key="level_filter"
    )

    # 점수 범위 선택
    score_range = st.slider(
        "Score range",
        min_value=0,
        max_value=100,
        key="score_filter"
    )

    # 날짜 범위 선택
    date_range = st.date_input(
        "Date range",
        min_value=min_date,
        max_value=max_date,
        key="date_filter"
    )
    
# 시작일과 종료일이 모두 선택됐는지 확인
if isinstance(date_range, tuple) and len(date_range) == 2:
    start_date, end_date = date_range
else:
    # 날짜 범위가 불완전하면 앱 중단
    st.warning("시작일과 종료일을 모두 선택하세요.")
    st.stop()

# 선택된 조건으로 데이터셋 필터링
filtered = df[
    (df["region"].isin(selected_regions)) &
    (df["category"].isin(selected_categories)) &
    (df["risk_level"].isin(selected_levels)) &
    (df["risk_score"].between(score_range[0], score_range[1])) &
    (df["date"].dt.date >= start_date) &
    (df["date"].dt.date <= end_date)
]

# 선택된 행 수 표시
st.write(f"Selected rows: {len(filtered):,}")

# 조건에 맞는 데이터가 없으면 앱 중단
if filtered.empty:
    st.warning("선택한 조건에 맞는 데이터가 없습니다.")
    st.stop()

# 요약 통계 계산
avg_score = filtered["risk_score"].mean()
max_score = filtered["risk_score"].max()
high_count = filtered[filtered["risk_level"].isin(["High", "Very High"])].shape[0]
high_ratio = high_count / len(filtered) * 100

# KPI 컬럼 4개 생성
col1, col2, col3, col4 = st.columns(4)

# 요약 지표 표시
col1.metric("Rows", f"{len(filtered):,}")
col2.metric("Average score", f"{avg_score:.1f}")
col3.metric("Max score", f"{max_score:.1f}")
col4.metric("High ratio", f"{high_ratio:.1f}%")

# 데이터 화면별 탭 생성
tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "Trend",         # 추이 분석 (일별/월별, 지역 비교)
    "Region",        # 지역 분석
    "Category",      # 카테고리 분석
    "Relationship",  # 관계 분석
    "Distribution",  # 점수 분포
    "Heatmap"        # 지역 x 카테고리 히트맵
])

# 추이 탭 표시
with tab1:
    # 보기 옵션: 집계 단위와 지역 비교 여부
    opt1, opt2 = st.columns(2)
    period = opt1.radio(
        "Time unit",
        ["Monthly", "Daily"],
        horizontal=True,
        key="trend_period"
    )
    compare = opt2.toggle(
        "Compare regions",
        value=False,
        key="trend_compare"
    )

    # 집계할 날짜 컬럼 만들기 (월별이면 각 달의 1일로 묶음)
    trend = filtered.copy()
    if period == "Monthly":
        trend["period"] = trend["date"].dt.to_period("M").dt.to_timestamp()
    else:
        trend["period"] = trend["date"]

    # 지역 비교면 지역별로, 아니면 전체로 평균 위험 점수 계산
    group_cols = ["period", "region"] if compare else ["period"]
    trend_summary = (
        trend
        .groupby(group_cols, as_index=False)
        .agg(risk_score=("risk_score", "mean"), rows=("risk_score", "size"))
    )

    # 라인 차트 생성 (지역 비교면 지역마다 선 하나)
    fig = px.line(
        trend_summary,
        x="period",
        y="risk_score",
        color="region" if compare else None,
        markers=(period == "Monthly"),
        hover_data={"rows": True},
        title=f"Average score over time ({period.lower()}"
              f"{', by region' if compare else ''})"
    )
    fig.update_layout(xaxis_title="date", yaxis_title="risk_score")

    # 차트 표시
    st.plotly_chart(fig, width="stretch")

    # 월별 보기일 때 가장 높았던 달을 한 줄로 요약
    if period == "Monthly":
        overall = (
            trend.groupby("period")["risk_score"].mean()
        )
        peak = overall.idxmax()
        st.caption(
            f"Highest monthly average: {peak:%Y-%m} "
            f"({overall.max():.1f}). Lowest: {overall.idxmin():%Y-%m} "
            f"({overall.min():.1f})."
        )
    
# 지역 탭 표시
with tab2:
    # 지역별 평균 위험 점수 계산
    region_summary = (
        filtered
        .groupby("region", as_index=False)["risk_score"]
        .mean()
        .sort_values("risk_score", ascending=False)
    )

    # 막대 차트 생성
    fig = px.bar(
        region_summary,
        x="region",
        y="risk_score",
        title="Average score by region"
    )

    # 차트 표시
    st.plotly_chart(fig, width="stretch")
    
# 카테고리 탭 표시
with tab3:
    # 카테고리·위험 등급별 건수 집계
    level_summary = (
        filtered
        .groupby(["category", "risk_level"], as_index=False)
        .size()
        .rename(columns={"size": "count"})
    )

    # 그룹 막대 차트 생성
    fig = px.bar(
        level_summary,
        x="category",
        y="count",
        color="risk_level",
        title="Level by category"
    )

    # 차트 표시
    st.plotly_chart(fig, width="stretch")


# 관계 탭 표시
with tab4:
    # 관계를 보여주는 산점도 생성
    fig = px.scatter(
        filtered,
        x="wind_speed",
        y="risk_score",
        color="risk_level",
        hover_data=["date", "region", "category"],
        title="Wind speed and score"
    )

    # 차트 표시
    st.plotly_chart(fig, width="stretch")

# 분포 탭 표시
with tab5:
    # 위험 점수 분포를 보여주는 히스토그램 생성
    fig = px.histogram(
        filtered,
        x="risk_score",
        nbins=20,
        title="Score distribution"
    )

    # 축 이름 지정
    fig.update_layout(
        xaxis_title="risk_score",
        yaxis_title="count"
    )

    # 차트 표시
    st.plotly_chart(fig, width="stretch")

# 히트맵 탭 표시
with tab6:
    # 칸에 표시할 지표 선택
    metric = st.radio(
        "Cell value",
        ["Average score", "High ratio (%)", "Rows"],
        horizontal=True,
        key="heatmap_metric"
    )

    # 지역 x 카테고리별 평균 점수, High 비율, 건수 계산
    cell = (
        filtered
        .assign(is_high=filtered["risk_level"].isin(["High", "Very High"]))
        .groupby(["region", "category"])
        .agg(
            avg_score=("risk_score", "mean"),
            high_ratio=("is_high", "mean"),
            rows=("risk_score", "size")
        )
        .reset_index()
    )
    cell["high_ratio"] = cell["high_ratio"] * 100

    # 선택한 지표를 지역(행) x 카테고리(열) 표로 바꿈
    value_col = {
        "Average score": "avg_score",
        "High ratio (%)": "high_ratio",
        "Rows": "rows"
    }[metric]
    grid = cell.pivot(index="region", columns="category", values=value_col)
    counts = cell.pivot(index="region", columns="category", values="rows")

    # 히트맵 생성 (값이 클수록 진한 빨강, 데이터 없는 칸은 빈칸)
    fig = px.imshow(
        grid,
        text_auto=".0f" if metric == "Rows" else ".1f",
        color_continuous_scale="Reds",
        aspect="auto",
        labels={"x": "category", "y": "region", "color": metric},
        title=f"{metric} by region and category"
    )

    # 호버에 그 칸의 건수도 함께 표시
    fig.update_traces(
        customdata=counts.values,
        hovertemplate=(
            "region: %{y}<br>category: %{x}<br>"
            + metric + ": %{z:.1f}<br>rows: %{customdata}<extra></extra>"
        )
    )

    # 차트 표시
    st.plotly_chart(fig, width="stretch")

    # 건수가 적은 칸은 평균이 불안정하므로 안내
    if metric != "Rows":
        top = cell.sort_values(value_col, ascending=False).iloc[0]
        st.caption(
            f"Highest: {top['region']} / {top['category']} "
            f"({top[value_col]:.1f}, {int(top['rows'])} rows). "
            "Cells with few rows can be unstable, so check the row count on hover."
        )

# 펼침 영역에 필터링된 데이터셋 표시
with st.expander("Show filtered data"):
    st.dataframe(
        filtered,
        width="stretch",  
	# 테이블을 페이지 너비에 맞춤
        hide_index=True            
	# 행 인덱스 숨김
    )

# 필터링된 데이터를 CSV 형식으로 변환
csv = filtered.to_csv(index=False).encode("utf-8-sig")

# 필터링된 데이터 다운로드 버튼 생성
st.download_button(
    label="Download filtered CSV",
    data=csv,
    file_name="filtered_data.csv",
    mime="text/csv"
)
