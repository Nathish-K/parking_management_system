import streamlit as st
from mysql.connector import Error

from db_connection import DatabaseConfigurationError
from main import ParkingLot
from utils.helpers import render_page_header, report_database_error


render_page_header(
    "Vehicle entry",
    "Register or verify a vehicle, then allocate its next available slot.",
)

parking = ParkingLot()

with st.form("vehicle_lookup_form"):
    vehicle_no = st.text_input(
        "Registration number",
        placeholder="TN01AB1234",
        max_chars=10,
    )
    vehicle_type = st.selectbox("Vehicle type", ("CAR", "BIKE"))
    check_vehicle = st.form_submit_button("Continue", type="primary")

if check_vehicle:
    st.session_state.pop("entry_request", None)
    if not parking.validate_vehicle(vehicle_no):
        st.error("Enter a valid registration number, for example TN01AB1234.")
    else:
        try:
            registration = parking.get_vehicle_registration(vehicle_no)
            if registration and registration["VehicleType"] != vehicle_type:
                st.session_state["entry_request"] = {
                    "vehicle_no": vehicle_no.strip().upper(),
                    "vehicle_type": vehicle_type,
                    "registered": True,
                    "type_mismatch": True,
                }
            else:
                st.session_state["entry_request"] = {
                    "vehicle_no": vehicle_no.strip().upper(),
                    "vehicle_type": vehicle_type,
                    "registered": registration is not None,
                    "type_mismatch": False,
                }
        except (Error, DatabaseConfigurationError) as error:
            report_database_error("Unable to check vehicle registration.", error)
        except ValueError as error:
            st.error(str(error))

entry_request = st.session_state.get("entry_request")
if entry_request:
    st.divider()
    st.markdown(
        "**{} · {}**".format(
            entry_request["vehicle_no"], entry_request["vehicle_type"]
        )
    )
    if entry_request["type_mismatch"]:
        st.error("This registration is already associated with a different vehicle type.")
    else:
        if entry_request["registered"]:
            st.info("This vehicle is registered. Enter its existing password.")
        else:
            st.info("New vehicle: create a password to secure its parking record.")

        with st.form("vehicle_entry_form"):
            password = st.text_input(
                "Password",
                type="password",
                autocomplete="new-password" if not entry_request["registered"] else "current-password",
            )
            confirm_password = None
            if not entry_request["registered"]:
                confirm_password = st.text_input(
                    "Confirm password",
                    type="password",
                    autocomplete="new-password",
                )
            submit_entry = st.form_submit_button(
                "Allocate parking slot", type="primary"
            )

        if submit_entry:
            try:
                result = parking.vehicle_entry_data(
                    entry_request["vehicle_no"],
                    entry_request["vehicle_type"],
                    password,
                    confirm_password,
                )
                if result["success"]:
                    st.session_state.pop("entry_request", None)
                    st.session_state["entry_success"] = result
                    st.rerun()
                else:
                    st.error(result["message"])
            except (Error, DatabaseConfigurationError) as error:
                report_database_error("Vehicle entry could not be completed.", error)

entry_success = st.session_state.pop("entry_success", None)
if entry_success:
    st.success(entry_success["message"])
    success_columns = st.columns(3)
    success_columns[0].metric("Vehicle", entry_success["vehicle_no"])
    success_columns[1].metric("Type", entry_success["vehicle_type"])
    success_columns[2].metric("Allocated slot", entry_success["slot_id"])
