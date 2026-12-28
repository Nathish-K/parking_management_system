import streamlit as st
from mysql.connector import Error

from db_connection import DatabaseConfigurationError
from main import ParkingLot
from utils.helpers import render_page_header, report_database_error


render_page_header(
    "Vehicle exit",
    "Verify the registered password before confirming the vehicle exit.",
)

parking = ParkingLot()
with st.form("vehicle_exit_lookup_form"):
    vehicle_no = st.text_input(
        "Registration number",
        placeholder="TN01AB1234",
        max_chars=10,
    )
    find_vehicle = st.form_submit_button("Find parked vehicle", type="primary")

if find_vehicle:
    st.session_state.pop("exit_vehicle", None)
    st.session_state.pop("exit_receipt", None)
    if not parking.validate_vehicle(vehicle_no):
        st.error("Enter a valid registration number, for example TN01AB1234.")
    else:
        normalized_vehicle_no = vehicle_no.strip().upper()
        attempts_by_vehicle = st.session_state.get("exit_attempts_by_vehicle", {})
        st.session_state["exit_attempts_remaining"] = attempts_by_vehicle.get(
            normalized_vehicle_no, 3
        )
        try:
            active_vehicle = parking.get_active_vehicle(normalized_vehicle_no)
            if active_vehicle is None:
                st.warning("This vehicle is not currently parked.")
            else:
                st.session_state["exit_vehicle"] = active_vehicle
        except (Error, DatabaseConfigurationError) as error:
            report_database_error("Unable to find the active parking record.", error)
        except ValueError as error:
            st.error(str(error))

active_vehicle = st.session_state.get("exit_vehicle")
receipt = None
if active_vehicle:
    st.divider()
    details = st.columns(3)
    details[0].metric("Vehicle", active_vehicle["VehicleNo"])
    details[1].metric("Type", active_vehicle["VehicleType"])
    details[2].metric("Allocated slot", active_vehicle["SlotID"])
    st.caption("Entry time: {}".format(active_vehicle["EntryTime"]))

    attempts_remaining = st.session_state.get("exit_attempts_remaining", 3)
    st.caption("Password attempts remaining: {} of 3".format(attempts_remaining))
    if attempts_remaining > 0:
        with st.form("vehicle_exit_confirmation_form"):
            password = st.text_input("Password", type="password", autocomplete="current-password")
            confirmed = st.checkbox("I confirm this vehicle is leaving the parking lot.")
            submit_exit = st.form_submit_button(
                "Verify password and confirm exit", type="primary"
            )

        if submit_exit:
            if not confirmed:
                st.error("Confirm the vehicle exit before continuing.")
            else:
                try:
                    result = parking.attempt_vehicle_exit(
                        active_vehicle["VehicleNo"], password
                    )
                    if result["status"] == "success":
                        receipt = result
                        st.session_state.pop("exit_vehicle", None)
                        st.session_state.pop("exit_attempts_remaining", None)
                        attempts_by_vehicle = dict(
                            st.session_state.get("exit_attempts_by_vehicle", {})
                        )
                        attempts_by_vehicle.pop(active_vehicle["VehicleNo"], None)
                        st.session_state["exit_attempts_by_vehicle"] = attempts_by_vehicle
                        st.session_state["exit_receipt"] = result
                    elif result["status"] == "invalid_password":
                        attempts_remaining -= 1
                        st.session_state["exit_attempts_remaining"] = attempts_remaining
                        attempts_by_vehicle = dict(
                            st.session_state.get("exit_attempts_by_vehicle", {})
                        )
                        attempts_by_vehicle[active_vehicle["VehicleNo"]] = attempts_remaining
                        st.session_state["exit_attempts_by_vehicle"] = attempts_by_vehicle
                        st.error(
                            "{} {} attempt(s) remaining.".format(
                                result["message"], attempts_remaining
                            )
                        )
                    else:
                        st.session_state.pop("exit_vehicle", None)
                        st.session_state.pop("exit_attempts_remaining", None)
                        st.warning(result["message"])
                except (Error, DatabaseConfigurationError) as error:
                    report_database_error("Vehicle exit could not be completed.", error)
    else:
        st.error("Authentication failed. This vehicle cannot exit.")
        if st.button("Start another exit check"):
            st.session_state.pop("exit_vehicle", None)
            st.session_state.pop("exit_attempts_remaining", None)
            st.rerun()

if receipt is None:
    receipt = st.session_state.get("exit_receipt")

if receipt:
    st.divider()
    st.subheader("Parking receipt")
    st.markdown(
        """
        <div class="receipt">
          <strong>Parking slot released successfully</strong>
        </div>
        """,
        unsafe_allow_html=True,
    )
    receipt_columns = st.columns(2)
    receipt_columns[0].write("**Vehicle number**")
    receipt_columns[0].write(receipt["vehicle_no"])
    receipt_columns[0].write("**Vehicle type**")
    receipt_columns[0].write(receipt["vehicle_type"])
    receipt_columns[0].write("**Allocated slot**")
    receipt_columns[0].write(receipt["slot_id"])
    receipt_columns[1].write("**Entry time**")
    receipt_columns[1].write(receipt["entry_time"].strftime("%d %b %Y, %I:%M %p"))
    receipt_columns[1].write("**Exit time**")
    receipt_columns[1].write(receipt["exit_time"].strftime("%d %b %Y, %I:%M %p"))
    receipt_columns[1].write("**Parking duration**")
    receipt_columns[1].write(str(receipt["duration"]).split(".")[0])
    st.metric("Charged hours", receipt["charged_hours"])
    st.metric("Total parking fee", "Rs. {:,.0f}".format(receipt["fee"]))
    if st.button("Clear receipt"):
        st.session_state.pop("exit_receipt", None)
        st.rerun()
