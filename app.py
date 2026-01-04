import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from simulation import SimulationEngine

st.set_page_config(page_title="集落シミュレーション", layout="wide")
st.title("集落人口シミュレーション")

with st.sidebar:
    st.header("パラメータ設定")

    initial_pop = st.number_input(
        "初期人口",
        min_value=10,
        max_value=1000,
        value=200,
        step=10,
    )

    birth_rate = st.slider(
        "出生率 (%)",
        min_value=0.0,
        max_value=10.0,
        value=2.5,
        step=0.1,
    ) / 100

    death_rate = st.slider(
        "死亡率 (%)",
        min_value=0.0,
        max_value=10.0,
        value=2.0,
        step=0.1,
    ) / 100

    sim_years = st.number_input(
        "シミュレーション年数",
        min_value=10,
        max_value=200,
        value=50,
        step=10,
    )

    seed = st.number_input(
        "乱数シード (再現性用)",
        min_value=0,
        max_value=99999,
        value=42,
    )

    run_button = st.button("シミュレーション実行", type="primary")

if run_button:
    engine = SimulationEngine(
        initial_population=initial_pop,
        birth_rate=birth_rate,
        death_rate=death_rate,
        seed=seed,
    )
    st.session_state.results = engine.run(sim_years)


@st.fragment
def display_simulation():
    results = st.session_state.results
    max_year = len(results) - 1

    year = st.slider("年", min_value=0, max_value=max_year, value=0, key="year_slider")

    current = results[year]
    st.metric("現在人口", f"{current['population']}人")

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("住民マップ")
        people_data = current["people"]
        if people_data:
            df = pd.DataFrame(people_data, columns=["id", "x", "y"])
            fig_map = go.Figure()
            fig_map.add_trace(go.Scattergl(
                x=df["x"],
                y=df["y"],
                mode="markers",
                marker=dict(size=8, color="blue"),
            ))
            fig_map.update_layout(
                title=f"{year}年目の住民分布",
                xaxis=dict(range=[0, 100], title="X座標"),
                yaxis=dict(range=[0, 100], title="Y座標"),
                height=500,
            )
            st.plotly_chart(fig_map, use_container_width=True)
        else:
            st.warning("住民がいません")

    with col2:
        st.subheader("人口推移")
        pop_data = pd.DataFrame([
            {"年": r["year"], "人口": r["population"]}
            for r in results
        ])
        fig_pop = go.Figure()
        fig_pop.add_trace(go.Scatter(
            x=pop_data["年"],
            y=pop_data["人口"],
            mode="lines+markers",
            name="人口",
            line=dict(color="green"),
            marker=dict(size=4),
        ))
        fig_pop.add_vline(x=year, line_dash="dash", line_color="red")
        fig_pop.update_layout(
            title="人口推移グラフ",
            xaxis_title="年",
            yaxis_title="人口",
            height=500,
        )
        st.plotly_chart(fig_pop, use_container_width=True)


if "results" in st.session_state:
    display_simulation()
else:
    st.info("サイドバーでパラメータを設定し、「シミュレーション実行」ボタンを押してください。")
