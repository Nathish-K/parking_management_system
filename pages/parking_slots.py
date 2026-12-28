from html import escape

import streamlit as st
from mysql.connector import Error

from db_connection import DatabaseConfigurationError
from main import ParkingLot
from utils.helpers import render_page_header, report_database_error


render_page_header(
    "Parking slots",
    "Live view of car and bike bays. Green indicates available; red indicates occupied.",
)

try:
    slots = ParkingLot().get_parking_slots()
except (Error, DatabaseConfigurationError) as error:
    report_database_error("Unable to load parking slot status.", error)
    st.stop()

if not slots:
    st.info("No parking slots are configured in the database.")
else:
    for slot_type, title in (("CAR", "Car parking"), ("BIKE", "Bike parking")):
        type_slots = [slot for slot in slots if slot["SlotType"] == slot_type]
        if not type_slots:
            continue
        occupied = sum(1 for slot in type_slots if slot["status"] == "Occupied")
        available = len(type_slots) - occupied
        st.subheader(title)
        st.caption(
            "{} available · {} occupied · {} total".format(
                available, occupied, len(type_slots)
            )
        )
        columns = st.columns(5)
        for index, slot in enumerate(type_slots):
            is_occupied = slot["status"] == "Occupied"
            style = "slot-occupied" if is_occupied else "slot-free"
            status_label = "Occupied" if is_occupied else "Available"
            with columns[index % len(columns)]:
                st.markdown(
                    '<div class="slot-card {}"><strong>{}</strong><span>{}</span></div>'.format(
                        style,
                        escape(str(slot["SlotID"])),
                        status_label,
                    ),
                    unsafe_allow_html=True,
                )
