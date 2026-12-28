import pandas as pd
import plotly.express as px
import streamlit as st
from mysql.connector import Error

from db_connection import DatabaseConfigurationError
from main import ParkingLot
from utils.helpers import render_page_header, report_database_error


render_page_header(
    "Daily collection",
    "A live breakdown of vehicles exited and fees collected today.",
)

try:
    collection = ParkingLot().get_daily_collection_data()
except (Error, DatabaseConfigurationError) as error:
    report_database_error("Unable to load the daily collection report.", error)
    st.stop()

cars = collection["CAR"]
bikes = collection["BIKE"]
total_vehicles = cars["vehicle_count"] + bikes["vehicle_count"]
total_collection = cars["collection"] + bikes["collection"]

st.caption("Report date: {}".format(collection["date"].strftime("%d %b %Y")))
metric_columns = st.columns(3)
metric_columns[0].metric("Cars exited", f'{cars["vehicle_count"]:,}')
metric_columns[1].metric("Bikes exited", f'{bikes["vehicle_count"]:,}')
metric_columns[2].metric("Total vehicles exited", f"{total_vehicles:,}")

metric_columns = st.columns(3)
metric_columns[0].metric("Car collection", "Rs. {:,.0f}".format(cars["collection"]))
metric_columns[1].metric("Bike collection", "Rs. {:,.0f}".format(bikes["collection"]))
metric_columns[2].metric("Total collection", "Rs. {:,.0f}".format(total_collection))

st.subheader("Collection by vehicle type")
chart_data = pd.DataFrame(
    {
        "Vehicle type": ["Car", "Bike"],
        "Collection (Rs.)": [
            float(cars["collection"]),
            float(bikes["collection"]),
        ],
    }
)
figure = px.bar(
    chart_data,
    x="Vehicle type",
    y="Collection (Rs.)",
    color="Vehicle type",
    color_discrete_map={"Car": "#3678a8", "Bike": "#8c78b8"},
    text="Collection (Rs.)",
)
figure.update_traces(texttemplate="Rs. %{y:,.0f}", textposition="outside")
figure.update_layout(
    showlegend=False,
    margin=dict(l=12, r=12, t=24, b=12),
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font_color="#334155",
    yaxis_title="Collection (Rs.)",
    xaxis_title="",
)
st.plotly_chart(figure, use_container_width=True)
