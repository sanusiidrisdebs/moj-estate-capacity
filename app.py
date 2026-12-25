import streamlit as st
import plotly.express as px
from src.etl import load_all_raw

st.set_page_config(page_title="MoJ Prison Estate Capacity", layout="wide")

st.title("UK Prison Estate Population & Capacity Monitor")
st.caption("Source: Ministry of Justice / HMPPS Monthly Prison Population Transparency Data (GOV.UK)")

df = load_all_raw()
latest_date = df["report_date"].max()
df_latest = df[df["report_date"] == latest_date].copy()

# Sidebar filters
st.sidebar.header("Filters")
groups = ["All"] + sorted(df_latest["estate_group"].unique().tolist())
selected_group = st.sidebar.selectbox("Estate Group", groups)
search_prison = st.sidebar.text_input("Search Establishment (e.g. Chelmsford, Berwyn)")

if selected_group != "All":
    df_latest = df_latest[df_latest["estate_group"] == selected_group]

if search_prison:
    df_latest = df_latest[df_latest["prison_name"].str.contains(search_prison, case=False, na=False)]

# KPI Row
total_pop = int(df_latest["population"].sum())
total_cap = int(df_latest["operational_capacity"].sum())
overall_occ = (total_pop / total_cap * 100) if total_cap > 0 else 0
over_100 = int((df_latest["occupancy_pct"] >= 100).sum())

c1, c2, c3, c4 = st.columns(4)
c1.metric("Total Population", f"{total_pop:,}")
c2.metric("Operational Capacity", f"{total_cap:,}")
c3.metric("Estate Occupancy", f"{overall_occ:.1f}%")
c4.metric("At or Above 100% Cap", f"{over_100} establishments")

st.divider()

# Top 20 Occupancy Chart
top_n = df_latest.sort_values("occupancy_pct", ascending=False).head(20)
fig = px.bar(
    top_n.sort_values("occupancy_pct", ascending=True),
    x="occupancy_pct",
    y="prison_name",
    color="occupancy_pct",
    color_continuous_scale="RdYlGn_r",
    orientation="h",
    title=f"Top 20 Establishments by Operational Capacity Occupancy ({latest_date.strftime('%b %Y')})",
    labels={"occupancy_pct": "Occupancy (%)", "prison_name": "Establishment"},
    hover_data=["population", "operational_capacity", "in_use_cna", "headroom"],
)
fig.add_vline(x=100, line_dash="dash", line_color="red", annotation_text="100% Operational Capacity")
st.plotly_chart(fig, use_container_width=True)

# Full Searchable Table
st.subheader("Establishment Breakdown")
st.dataframe(
    df_latest.sort_values("occupancy_pct", ascending=False)[
        ["prison_name", "estate_group", "baseline_cna", "in_use_cna", "operational_capacity", "population", "occupancy_pct", "headroom"]
    ],
    use_container_width=True,
    hide_index=True,
)
