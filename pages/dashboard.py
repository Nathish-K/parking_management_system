import pandas as pd
import plotly.express as px
import streamlit as st
from mysql.connector import Error

from db_connection import DatabaseConfigurationError
from main import ParkingLot
from utils.helpers import render_page_header, report_database_error


render_page_header(
    "Parking overview",
    "Live capacity, vehicle activity, and today's collection.",
)

parking = ParkingLot()
try:
    dashboard = parking.get_dashboard_data()
except (Error, DatabaseConfigurationError) as error:
    report_database_error("Unable to load the parking dashboard.", error)
    st.stop()

metrics = dashboard["metrics"]
metric_columns = st.columns(3)
metric_columns[0].metric("Total slots", f'{metrics["total_slots"]:,}')
metric_columns[1].metric("Occupied slots", f'{metrics["occupied_slots"]:,}')
metric_columns[2].metric("Available slots", f'{metrics["available_slots"]:,}')

metric_columns = st.columns(3)
metric_columns[0].metric("Parked cars", f'{metrics["parked_cars"]:,}')
metric_columns[1].metric("Parked bikes", f'{metrics["parked_bikes"]:,}')
metric_columns[2].metric(
    "Today’s collection", "Rs. {:,.0f}".format(metrics["today_collection"])
)

st.subheader("Parking activity")
chart_columns = st.columns(2)
with chart_columns[0]:
    st.markdown("**Slot occupancy**")
    occupancy = pd.DataFrame(
        {
            "Status": ["Occupied", "Available"],
            "Slots": [metrics["occupied_slots"], metrics["available_slots"]],
        }
    )
    figure = px.pie(
        occupancy,
        names="Status",
        values="Slots",
        hole=0.68,
        color="Status",
        color_discrete_map={"Occupied": "#d6524d", "Available": "#28a879"},
    )
    figure.update_layout(
        margin=dict(l=12, r=12, t=16, b=12),
        legend_title_text="",
        paper_bgcolor="rgba(0,0,0,0)",
        font_color="#334155",
    )
    figure.update_traces(textinfo="label+value", textposition="outside")
    st.plotly_chart(figure, use_container_width=True)

with chart_columns[1]:
    st.markdown("**Currently parked by vehicle type**")
    distribution = pd.DataFrame(
        {
            "Vehicle type": ["Cars", "Bikes"],
            "Vehicles": [metrics["parked_cars"], metrics["parked_bikes"]],
        }
    )
    figure = px.bar(
        distribution,
        x="Vehicle type",
        y="Vehicles",
        color="Vehicle type",
        color_discrete_map={"Cars": "#3678a8", "Bikes": "#8c78b8"},
        text="Vehicles",
    )
    figure.update_layout(
        showlegend=False,
        margin=dict(l=12, r=12, t=16, b=12),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font_color="#334155",
        yaxis_title="Vehicles",
        xaxis_title="",
    )
    st.plotly_chart(figure, use_container_width=True)

st.subheader("Recent parking activity")
activity = dashboard["recent_activity"]
if activity:
    activity_frame = pd.DataFrame(activity).rename(
        columns={
            "VehicleNo": "Vehicle",
            "VehicleType": "Type",
            "SlotID": "Slot",
            "EntryTime": "Entry time",
            "ExitTime": "Exit time",
            "Fee": "Fee (Rs.)",
            "ActivityStatus": "Status",
        }
    )
    st.dataframe(
        activity_frame[
            ["Vehicle", "Type", "Slot", "Entry time", "Exit time", "Status", "Fee (Rs.)"]
        ],
        use_container_width=True,
        hide_index=True,
    )
else:
    st.info("No parking activity is available yet.")
