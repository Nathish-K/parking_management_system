import pandas as pd
import streamlit as st
from mysql.connector import Error

from db_connection import DatabaseConfigurationError
from main import ParkingLot
from utils.helpers import render_page_header, report_database_error


render_page_header(
    "Vehicle search",
    "Find registration details and check whether a vehicle is currently parked.",
)

with st.form("vehicle_search_form"):
    vehicle_no = st.text_input(
        "Registration number",
        placeholder="TN01AB1234",
        max_chars=10,
    )
    search = st.form_submit_button("Search vehicle", type="primary")

if search:
    parking = ParkingLot()
    if not parking.validate_vehicle(vehicle_no):
        st.error("Enter a valid registration number, for example TN01AB1234.")
    else:
        try:
            vehicle = parking.search_vehicle_data(vehicle_no)
            if vehicle is None:
                st.info("No registered vehicle was found for that registration number.")
            else:
                st.subheader("Vehicle details")
                st.dataframe(
                    pd.DataFrame(
                        [
                            {
                                "Vehicle number": vehicle["VehicleNo"],
                                "Vehicle type": vehicle["VehicleType"],
                                "Current parking slot": vehicle["SlotID"] or "N/A",
                                "Entry time": vehicle["EntryTime"] or "N/A",
                                "Parking status": vehicle["ParkingStatus"],
                            }
                        ]
                    ),
                    use_container_width=True,
                    hide_index=True,
                )
        except (Error, DatabaseConfigurationError) as error:
            report_database_error("Unable to search for the vehicle.", error)
        except ValueError as error:
            st.error(str(error))
