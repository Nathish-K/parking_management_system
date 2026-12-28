
from datetime import datetime
from getpass import getpass
import hashlib
import hmac
import logging
import math
import re
import secrets

from mysql.connector import Error
from db_connection import DatabaseConfigurationError, get_connection


logger = logging.getLogger(__name__)


# ==========================================
# PASSWORD MANAGEMENT
# ==========================================

def create_password_hash(password):
    salt = secrets.token_hex(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        salt.encode(),
        200000
    ).hex()

    return salt + "$" + password_hash


def verify_password(password, stored_hash):
    try:
        salt, original_hash = stored_hash.split("$")

        new_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode(),
            salt.encode(),
            200000
        ).hex()

        return hmac.compare_digest(new_hash, original_hash)

    except ValueError:
        return False


def set_password():
    while True:
        password = getpass("Create password: ")

        if len(password) < 4:
            print("Password must contain at least 4 characters!")
            continue

        confirm = getpass("Confirm password: ")

        if password != confirm:
            print("Passwords do not match!")
            continue

        return create_password_hash(password)


# ==========================================
# VEHICLE CLASS
# ==========================================

class Vehicle:

    def __init__(self, vehicle_no, vehicle_type,
                 entry_time, password_hash):

        self.vehicle_no = vehicle_no
        self.vehicle_type = vehicle_type
        self.entry_time = entry_time
        self.password_hash = password_hash


# ==========================================
# PARKING LOT CLASS
# ==========================================

class ParkingLot:

    # --------------------------------------
    # DATABASE CONNECTION
    # --------------------------------------

    def connect(self):
        return get_connection()

    @staticmethod
    def _close_database_resources(connection, cursor):
        try:
            if cursor is not None:
                cursor.close()
        finally:
            connection.close()

    @staticmethod
    def normalize_vehicle_number(vehicle_no):
        return vehicle_no.strip().upper()

    # --------------------------------------
    # VEHICLE VALIDATION
    # --------------------------------------

    def validate_vehicle(self, vehicle):
        return bool(
            re.fullmatch(
                r"[A-Z]{2}[0-9]{2}[A-Z]{1,2}[0-9]{4}",
                self.normalize_vehicle_number(vehicle),
                flags=re.ASCII,
            )
        )

    @staticmethod
    def calculate_parking_fee(vehicle_type, duration):
        charged_hours = max(1, math.ceil(duration.total_seconds() / 3600))
        if vehicle_type == "CAR":
            fee = 30 + (charged_hours - 1) * 20
        else:
            fee = 10 + (charged_hours - 1) * 5
        return charged_hours, fee

    def get_vehicle_registration(self, vehicle_no):
        vehicle_no = self.normalize_vehicle_number(vehicle_no)
        if not self.validate_vehicle(vehicle_no):
            raise ValueError("Invalid vehicle registration number.")

        connection = self.connect()
        cursor = None
        try:
            cursor = connection.cursor(dictionary=True)
            cursor.execute(
                """
                SELECT VehicleType
                FROM Vehicles
                WHERE VehicleNo = %s
                """,
                (vehicle_no,),
            )
            return cursor.fetchone()
        finally:
            self._close_database_resources(connection, cursor)

    def vehicle_entry_data(
        self, vehicle_no, vehicle_type, password, confirm_password=None
    ):
        vehicle_no = self.normalize_vehicle_number(vehicle_no)
        vehicle_type = vehicle_type.strip().upper()

        if not self.validate_vehicle(vehicle_no):
            return {"success": False, "message": "Invalid vehicle registration number."}
        if vehicle_type not in ("CAR", "BIKE"):
            return {"success": False, "message": "Choose CAR or BIKE as the vehicle type."}

        connection = self.connect()
        cursor = None
        try:
            cursor = connection.cursor(dictionary=True)
            connection.start_transaction()

            cursor.execute(
                """
                SELECT RecordID
                FROM ParkingRecords
                WHERE VehicleNo = %s
                AND ExitTime IS NULL
                FOR UPDATE
                """,
                (vehicle_no,),
            )
            if cursor.fetchone():
                connection.rollback()
                return {"success": False, "message": "Vehicle is already parked."}

            cursor.execute(
                """
                SELECT VehicleType, PasswordHash
                FROM Vehicles
                WHERE VehicleNo = %s
                FOR UPDATE
                """,
                (vehicle_no,),
            )
            existing_vehicle = cursor.fetchone()

            if existing_vehicle:
                if existing_vehicle["VehicleType"] != vehicle_type:
                    connection.rollback()
                    return {
                        "success": False,
                        "message": "Vehicle type does not match registered details.",
                    }
                if not verify_password(password or "", existing_vehicle["PasswordHash"]):
                    connection.rollback()
                    return {"success": False, "message": "Incorrect password."}
            else:
                if not password or len(password) < 4:
                    connection.rollback()
                    return {
                        "success": False,
                        "message": "Password must contain at least 4 characters.",
                    }
                if password != confirm_password:
                    connection.rollback()
                    return {"success": False, "message": "Passwords do not match."}

                cursor.execute(
                    """
                    INSERT INTO Vehicles (VehicleNo, VehicleType, PasswordHash)
                    VALUES (%s, %s, %s)
                    """,
                    (vehicle_no, vehicle_type, create_password_hash(password)),
                )

            cursor.execute(
                """
                SELECT SlotID
                FROM ParkingSlots
                WHERE SlotType = %s
                AND status = 'Free'
                ORDER BY SlotID
                LIMIT 1
                FOR UPDATE
                """,
                (vehicle_type,),
            )
            slot = cursor.fetchone()
            if slot is None:
                connection.rollback()
                return {
                    "success": False,
                    "message": "{} parking is full.".format(vehicle_type.title()),
                }

            entry_time = datetime.now()
            cursor.execute(
                """
                INSERT INTO ParkingRecords (VehicleNo, SlotID, EntryTime)
                VALUES (%s, %s, %s)
                """,
                (vehicle_no, slot["SlotID"], entry_time),
            )
            cursor.execute(
                """
                UPDATE ParkingSlots
                SET status = 'Occupied'
                WHERE SlotID = %s
                """,
                (slot["SlotID"],),
            )
            connection.commit()
            return {
                "success": True,
                "message": "Vehicle parked successfully.",
                "vehicle_no": vehicle_no,
                "vehicle_type": vehicle_type,
                "slot_id": slot["SlotID"],
                "entry_time": entry_time,
            }
        except Error:
            connection.rollback()
            logger.exception("Vehicle entry failed.")
            raise
        finally:
            self._close_database_resources(connection, cursor)

    # --------------------------------------
    # VEHICLE ENTRY
    # --------------------------------------

    def vehicle_entry(self):
        vehicle_no = input(
            "Enter vehicle number: "
        ).strip().upper()

        if not self.validate_vehicle(vehicle_no):
            print("Invalid vehicle number!")
            return

        vehicle_type = input(
            "Enter vehicle type (CAR/BIKE): "
        ).strip().upper()

        try:
            registration = self.get_vehicle_registration(vehicle_no)
            if registration:
                print("Registered vehicle found.")
                password = getpass("Enter your password: ")
                confirmation = None
            else:
                password = getpass("Create password: ")
                confirmation = getpass("Confirm password: ")

            result = self.vehicle_entry_data(
                vehicle_no, vehicle_type, password, confirmation
            )
            if not result["success"]:
                print(result["message"])
                return

            print("\nVehicle parked successfully!")
            print("Vehicle number:", result["vehicle_no"])
            print("Vehicle type:", result["vehicle_type"])
            print("Allocated slot:", result["slot_id"])
        except (Error, DatabaseConfigurationError, ValueError) as error:
            print("Entry failed:", error)

    # --------------------------------------
    # VEHICLE EXIT
    # --------------------------------------

    def get_active_vehicle(self, vehicle_no):
        vehicle_no = self.normalize_vehicle_number(vehicle_no)
        if not self.validate_vehicle(vehicle_no):
            raise ValueError("Invalid vehicle registration number.")

        connection = self.connect()
        cursor = None
        try:
            cursor = connection.cursor(dictionary=True)
            cursor.execute(
                """
                SELECT p.SlotID, p.EntryTime, v.VehicleNo, v.VehicleType
                FROM ParkingRecords AS p
                JOIN Vehicles AS v ON p.VehicleNo = v.VehicleNo
                WHERE p.VehicleNo = %s
                AND p.ExitTime IS NULL
                """,
                (vehicle_no,),
            )
            return cursor.fetchone()
        finally:
            self._close_database_resources(connection, cursor)

    def attempt_vehicle_exit(self, vehicle_no, password):
        vehicle_no = self.normalize_vehicle_number(vehicle_no)
        if not self.validate_vehicle(vehicle_no):
            return {"status": "invalid_input", "message": "Invalid vehicle registration number."}

        connection = self.connect()
        cursor = None
        try:
            cursor = connection.cursor(dictionary=True)
            connection.start_transaction()
            cursor.execute(
                """
                SELECT
                    p.RecordID, p.SlotID, p.EntryTime,
                    v.VehicleNo, v.VehicleType, v.PasswordHash
                FROM ParkingRecords AS p
                JOIN Vehicles AS v ON p.VehicleNo = v.VehicleNo
                WHERE p.VehicleNo = %s
                AND p.ExitTime IS NULL
                FOR UPDATE
                """,
                (vehicle_no,),
            )
            vehicle_data = cursor.fetchone()
            if vehicle_data is None:
                connection.rollback()
                return {"status": "not_parked", "message": "Vehicle is not currently parked."}

            if not verify_password(password or "", vehicle_data["PasswordHash"]):
                connection.rollback()
                return {"status": "invalid_password", "message": "Incorrect password."}

            exit_time = datetime.now()
            entry_time = vehicle_data["EntryTime"]
            duration = exit_time - entry_time
            charged_hours, fee = self.calculate_parking_fee(
                vehicle_data["VehicleType"], duration
            )
            cursor.execute(
                """
                UPDATE ParkingRecords
                SET ExitTime = %s, Fee = %s
                WHERE RecordID = %s
                """,
                (exit_time, fee, vehicle_data["RecordID"]),
            )
            cursor.execute(
                """
                UPDATE ParkingSlots
                SET status = 'Free'
                WHERE SlotID = %s
                """,
                (vehicle_data["SlotID"],),
            )
            connection.commit()
            return {
                "status": "success",
                "vehicle_no": vehicle_data["VehicleNo"],
                "vehicle_type": vehicle_data["VehicleType"],
                "slot_id": vehicle_data["SlotID"],
                "entry_time": entry_time,
                "exit_time": exit_time,
                "duration": duration,
                "charged_hours": charged_hours,
                "fee": fee,
            }
        except Error:
            connection.rollback()
            logger.exception("Vehicle exit failed.")
            raise
        finally:
            self._close_database_resources(connection, cursor)

    def vehicle_exit(self):
        vehicle_no = input(
            "Enter vehicle number: "
        ).strip().upper()

        if not self.validate_vehicle(vehicle_no):
            print("Invalid vehicle number!")
            return

        try:
            if self.get_active_vehicle(vehicle_no) is None:
                print("Vehicle is not currently parked.")
                return

            print("\nPassword verification required!")
            for attempt in range(3):
                result = self.attempt_vehicle_exit(
                    vehicle_no, getpass("Enter your password: ")
                )
                if result["status"] == "success":
                    self._print_receipt(result)
                    return
                if result["status"] == "not_parked":
                    print(result["message"])
                    return
                remaining = 2 - attempt
                print("Incorrect password. Attempts remaining:", remaining)

            print("Access denied! Vehicle cannot exit.")
        except (Error, DatabaseConfigurationError, ValueError) as error:
            print("Exit failed:", error)

    @staticmethod
    def _print_receipt(receipt):
        print("\n========== PARKING RECEIPT ==========")
        print("Vehicle number:", receipt["vehicle_no"])
        print("Vehicle type:", receipt["vehicle_type"])
        print("Parking slot:", receipt["slot_id"])
        print("Entry time:", receipt["entry_time"])
        print("Exit time:", receipt["exit_time"])
        print("Duration:", receipt["duration"])
        print("Charged hours:", receipt["charged_hours"])
        print("Parking fee: Rs.", receipt["fee"])
        print("=====================================")

    # --------------------------------------
    # SEARCH VEHICLE
    # --------------------------------------

    def search_vehicle_data(self, vehicle_no):
        vehicle_no = self.normalize_vehicle_number(vehicle_no)
        if not self.validate_vehicle(vehicle_no):
            raise ValueError("Invalid vehicle registration number.")
        connection = self.connect()
        cursor = None
        try:
            cursor = connection.cursor(dictionary=True)
            cursor.execute(
                """
                SELECT
                    v.VehicleNo,
                    v.VehicleType,
                    p.SlotID,
                    p.EntryTime,
                    CASE
                        WHEN p.RecordID IS NULL THEN 'Not parked'
                        ELSE 'Parked'
                    END AS ParkingStatus
                FROM Vehicles AS v
                LEFT JOIN ParkingRecords AS p
                    ON v.VehicleNo = p.VehicleNo
                    AND p.ExitTime IS NULL
                WHERE v.VehicleNo = %s
                LIMIT 1
                """,
                (vehicle_no,),
            )
            return cursor.fetchone()
        finally:
            self._close_database_resources(connection, cursor)

    def search_vehicle(self):
        vehicle_no = input("Enter vehicle number: ").strip().upper()
        try:
            vehicle = self.search_vehicle_data(vehicle_no)
            if vehicle is None:
                print("Vehicle is not registered.")
                return
            print("\n========== VEHICLE FOUND ==========")
            print("Vehicle Number:", vehicle["VehicleNo"])
            print("Vehicle Type:", vehicle["VehicleType"])
            print("Parking Slot:", vehicle["SlotID"] or "N/A")
            print("Entry Time:", vehicle["EntryTime"] or "N/A")
            print("Parking Status:", vehicle["ParkingStatus"])
            print("===================================")
        except (Error, DatabaseConfigurationError, ValueError) as error:
            print("Search failed:", error)

    # --------------------------------------
    # DISPLAY PARKING SLOTS
    # --------------------------------------

    def get_parking_slots(self):
        connection = self.connect()
        cursor = None
        try:
            cursor = connection.cursor(dictionary=True)
            cursor.execute(
                """
                SELECT SlotID, SlotType, status
                FROM ParkingSlots
                ORDER BY SlotType, SlotID
                """
            )
            return cursor.fetchall()
        finally:
            self._close_database_resources(connection, cursor)

    def display_slots(self):
        try:
            slots = self.get_parking_slots()
            car_free = sum(
                1 for slot in slots
                if slot["SlotType"] == "CAR" and slot["status"] == "Free"
            )
            bike_free = sum(
                1 for slot in slots
                if slot["SlotType"] == "BIKE" and slot["status"] == "Free"
            )
            occupied = sum(1 for slot in slots if slot["status"] != "Free")
            print("\n========== PARKING SLOTS ==========")
            for slot in slots:
                print(slot["SlotID"], ":", slot["status"])
            print("\n========== PARKING SUMMARY ==========")
            print("Total slots:", len(slots))
            print("Occupied slots:", occupied)
            print("Free slots:", len(slots) - occupied)
            print("Free car slots:", car_free)
            print("Free bike slots:", bike_free)
        except (Error, DatabaseConfigurationError) as error:
            print("Unable to display slots:", error)

    def get_dashboard_data(self):
        connection = self.connect()
        cursor = None
        try:
            cursor = connection.cursor(dictionary=True)
            cursor.execute(
                """
                SELECT
                    COUNT(*) AS total_slots,
                    COALESCE(SUM(status = 'Occupied'), 0) AS occupied_slots,
                    COALESCE(SUM(status = 'Free'), 0) AS available_slots
                FROM ParkingSlots
                """
            )
            slot_summary = cursor.fetchone() or {}

            cursor.execute(
                """
                SELECT
                    COUNT(CASE WHEN v.VehicleType = 'CAR' THEN 1 END) AS parked_cars,
                    COUNT(CASE WHEN v.VehicleType = 'BIKE' THEN 1 END) AS parked_bikes
                FROM ParkingRecords AS p
                JOIN Vehicles AS v ON p.VehicleNo = v.VehicleNo
                WHERE p.ExitTime IS NULL
                """
            )
            parked_summary = cursor.fetchone() or {}

            cursor.execute(
                """
                SELECT COALESCE(SUM(Fee), 0) AS collection
                FROM ParkingRecords
                WHERE ExitTime IS NOT NULL
                AND DATE(ExitTime) = CURDATE()
                """
            )
            collection = cursor.fetchone() or {}

            cursor.execute(
                """
                SELECT
                    p.VehicleNo,
                    v.VehicleType,
                    p.SlotID,
                    p.EntryTime,
                    p.ExitTime,
                    p.Fee,
                    CASE
                        WHEN p.ExitTime IS NULL THEN 'Parked'
                        ELSE 'Exited'
                    END AS ActivityStatus
                FROM ParkingRecords AS p
                JOIN Vehicles AS v ON p.VehicleNo = v.VehicleNo
                ORDER BY COALESCE(p.ExitTime, p.EntryTime) DESC
                LIMIT 10
                """
            )
            recent_activity = cursor.fetchall()
            return {
                "metrics": {
                    "total_slots": slot_summary.get("total_slots", 0) or 0,
                    "occupied_slots": slot_summary.get("occupied_slots", 0) or 0,
                    "available_slots": slot_summary.get("available_slots", 0) or 0,
                    "parked_cars": parked_summary.get("parked_cars", 0) or 0,
                    "parked_bikes": parked_summary.get("parked_bikes", 0) or 0,
                    "today_collection": collection.get("collection", 0) or 0,
                },
                "recent_activity": recent_activity,
            }
        finally:
            self._close_database_resources(connection, cursor)

    # --------------------------------------
    # DAILY COLLECTION
    # --------------------------------------

    def get_daily_collection_data(self):
        connection = self.connect()
        cursor = None
        try:
            cursor = connection.cursor(dictionary=True)
            cursor.execute(
                """
                SELECT
                    v.VehicleType,
                    COUNT(*) AS vehicle_count,
                    COALESCE(SUM(p.Fee), 0) AS collection
                FROM ParkingRecords AS p
                JOIN Vehicles AS v ON p.VehicleNo = v.VehicleNo
                WHERE p.ExitTime IS NOT NULL
                AND DATE(p.ExitTime) = CURDATE()
                GROUP BY v.VehicleType
                """
            )
            result = {
                "CAR": {"vehicle_count": 0, "collection": 0},
                "BIKE": {"vehicle_count": 0, "collection": 0},
            }
            for row in cursor.fetchall():
                result[row["VehicleType"]] = {
                    "vehicle_count": row["vehicle_count"],
                    "collection": row["collection"] or 0,
                }
            result["date"] = datetime.now().date()
            return result
        finally:
            self._close_database_resources(connection, cursor)

    def daily_collection(self):
        try:
            result = self.get_daily_collection_data()
            car = result["CAR"]
            bike = result["BIKE"]
            print("\n========== DAILY COLLECTION ==========")
            print("Date:", result["date"])
            print("\nCAR DETAILS")
            print("Vehicles:", car["vehicle_count"])
            print("Collection: Rs.", car["collection"])
            print("\nBIKE DETAILS")
            print("Vehicles:", bike["vehicle_count"])
            print("Collection: Rs.", bike["collection"])
            print("\nTOTAL VEHICLES:", car["vehicle_count"] + bike["vehicle_count"])
            print("TOTAL COLLECTION: Rs.", car["collection"] + bike["collection"])
            print("======================================")
        except (Error, DatabaseConfigurationError) as error:
            print("Collection report failed:", error)


# ==========================================
# MAIN MENU
# ==========================================

def main():

    parking = ParkingLot()

    while True:

        print("\n========== MALL PARKING SYSTEM ==========")

        print("1. Vehicle Entry")
        print("2. Vehicle Exit")
        print("3. Search Vehicle")
        print("4. Display Slot Status")
        print("5. Daily Collection")
        print("6. Exit Program")

        choice = input("\nEnter your choice: ").strip()

        if choice == "1":
            parking.vehicle_entry()

        elif choice == "2":
            parking.vehicle_exit()

        elif choice == "3":
            parking.search_vehicle()

        elif choice == "4":
            parking.display_slots()

        elif choice == "5":
            parking.daily_collection()

        elif choice == "6":
            print("Thank you for using Mall Parking System!")
            break

        else:
            print("Invalid choice! Please try again!")


# ==========================================
# PROGRAM ENTRY POINT
# ==========================================

if __name__ == "__main__":
    main()
