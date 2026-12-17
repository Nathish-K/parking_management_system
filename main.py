
from datetime import datetime
import os

car_slots = {}
bike_slots = {}

for i in range(1, 21):
    car_slots[f"C{i:02d}"] = "Free"

for i in range(1, 31):
    bike_slots[f"B{i:02d}"] = "Free"

parked = {}

PARKED_FILE = "parked.txt"
HISTORY_FILE = "history.txt"


def validate_vehicle(vehicle):
    vehicle = vehicle.strip().upper()

    if len(vehicle) not in (9, 10):
        return False

    if not vehicle[0:2].isalpha():
        return False

    if not vehicle[2:4].isdigit():
        return False

    if not vehicle[4:-4].isalpha():
        return False

    if len(vehicle[4:-4]) not in (1, 2):
        return False

    if not vehicle[-4:].isdigit():
        return False

    return True


def load_parked():
    if not os.path.exists(PARKED_FILE):
        return

    with open(PARKED_FILE, "r") as file:
        next(file, None)

        for line in file:
            line = line.strip()

            if not line:
                continue

            parts = line.split("|")

            if len(parts) != 4:
                print("Invalid parked record:", line)
                continue

            slot, vehicle_no, vehicle_type, entry_time = parts

            if slot not in car_slots and slot not in bike_slots:
                print("Invalid parking slot:", slot)
                continue

            if vehicle_type == "CAR" and slot not in car_slots:
                print("Invalid car slot:", slot)
                continue

            if vehicle_type == "BIKE" and slot not in bike_slots:
                print("Invalid bike slot:", slot)
                continue

            if vehicle_type not in ("CAR", "BIKE"):
                print("Invalid vehicle type:", vehicle_type)
                continue

            try:
                entry_time = datetime.strptime(
                    entry_time, "%d-%m-%Y %H:%M:%S"
                )
            except ValueError:
                print("Invalid entry time:", line)
                continue

            if slot in parked:
                print("Duplicate slot record:", slot)
                continue

            if any(
                details["vehicle_no"] == vehicle_no
                for details in parked.values()
            ):
                print("Duplicate vehicle record:", vehicle_no)
                continue

            parked[slot] = {
                "vehicle_no": vehicle_no,
                "type": vehicle_type,
                "entry_time": entry_time
            }

            if vehicle_type == "CAR":
                car_slots[slot] = "Occupied"
            else:
                bike_slots[slot] = "Occupied"


def save_parked():
    with open(PARKED_FILE, "w") as file:
        file.write("Slot|VehicleNo|Type|EntryTime\n")

        for slot, details in parked.items():
            entry_time = details["entry_time"].strftime(
                "%d-%m-%Y %H:%M:%S"
            )

            record = (
                f"{slot}|{details['vehicle_no']}|"
                f"{details['type']}|{entry_time}\n"
            )

            file.write(record)


def save_history(vehicle_no, vehicle_type,
                 entry_time, exit_time, fee):

    file_exists = os.path.exists(HISTORY_FILE)

    with open(HISTORY_FILE, "a") as file:

        if not file_exists or os.path.getsize(HISTORY_FILE) == 0:
            file.write("Date|VehicleNo|Type|Entry|Exit|Fee\n")

        record = (
            f"{exit_time.strftime('%d-%m-%Y')}|"
            f"{vehicle_no}|{vehicle_type}|"
            f"{entry_time.strftime('%H:%M')}|"
            f"{exit_time.strftime('%H:%M')}|"
            f"{fee}\n"
        )

        file.write(record)


def vehicle_entry():
    vehicle_no = input("Enter vehicle number: ").strip().upper()

    if not validate_vehicle(vehicle_no):
        print("Invalid vehicle number!")
        return

    for details in parked.values():
        if details["vehicle_no"] == vehicle_no:
            print("Vehicle is already parked!")
            return

    vehicle_type = input(
        "Enter vehicle type (CAR/BIKE): "
    ).strip().upper()

    if vehicle_type not in ["CAR", "BIKE"]:
        print("Invalid vehicle type!")
        return

    if vehicle_type == "CAR":
        slots = car_slots
    else:
        slots = bike_slots

    for slot, status in slots.items():
        if status == "Free":
            entry_time = datetime.now()

            parked[slot] = {
                "vehicle_no": vehicle_no,
                "type": vehicle_type,
                "entry_time": entry_time
            }

            slots[slot] = "Occupied"

            save_parked()

            print("\nVehicle parked successfully!")
            print("Vehicle number:", vehicle_no)
            print("Vehicle type:", vehicle_type)
            print("Allocated slot:", slot)
            print(
                "Entry time:",
                entry_time.strftime("%d-%m-%Y %H:%M:%S")
            )

            return

    print(vehicle_type, "parking is full!")


def vehicle_exit():
    vehicle_no = input("Enter vehicle number: ").strip().upper()

    if not validate_vehicle(vehicle_no):
        print("Invalid vehicle number!")
        return

    found_slot = None

    for slot, details in parked.items():
        if details["vehicle_no"] == vehicle_no:
            found_slot = slot
            break

    if found_slot is None:
        print("Vehicle is not parked!")
        return

    details = parked[found_slot]

    vehicle_type = details["type"]
    entry_time = details["entry_time"]
    exit_time = datetime.now()

    duration = exit_time - entry_time

    duration_minutes = int(duration.total_seconds() // 60)

    charged_hours = max(1, (duration_minutes + 59) // 60)

    if vehicle_type == "CAR":
        fee = 30 + (charged_hours - 1) * 20
    else:
        fee = 10 + (charged_hours - 1) * 5

    print("\n========== PARKING RECEIPT ==========")

    print("Vehicle number:", vehicle_no)
    print("Vehicle type:", vehicle_type)
    print("Parking slot:", found_slot)

    print(
        "Entry time:",
        entry_time.strftime("%d-%m-%Y %H:%M:%S")
    )

    print(
        "Exit time:",
        exit_time.strftime("%d-%m-%Y %H:%M:%S")
    )

    print("Duration:", duration)
    print("Charged hours:", charged_hours)
    print("Parking fee: Rs.", fee)

    print("=====================================")

    save_history(
        vehicle_no,
        vehicle_type,
        entry_time,
        exit_time,
        fee
    )

    if vehicle_type == "CAR":
        car_slots[found_slot] = "Free"
    else:
        bike_slots[found_slot] = "Free"

    del parked[found_slot]

    save_parked()

    print("Parking slot released successfully!")


def search_vehicle():
    vehicle_no = input("Enter vehicle number: ").strip().upper()

    if not validate_vehicle(vehicle_no):
        print("Invalid vehicle number!")
        return

    found = False

    for slot, details in parked.items():
        if details["vehicle_no"] == vehicle_no:
            print("\n========== VEHICLE FOUND ==========")

            print("Vehicle Number:", vehicle_no)
            print("Vehicle Type:", details["type"])
            print("Parking Slot:", slot)

            print(
                "Entry Time:",
                details["entry_time"].strftime(
                    "%d-%m-%Y %H:%M:%S"
                )
            )

            print("===================================")

            found = True
            break

    if not found:
        print("Vehicle not found!")


def daily_collection():
    today = datetime.now().strftime("%d-%m-%Y")

    car_count = 0
    bike_count = 0

    car_collection = 0
    bike_collection = 0

    if not os.path.exists(HISTORY_FILE):
        print("No parking history found!")
        return

    with open(HISTORY_FILE, "r") as file:
        next(file, None)

        for line in file:
            line = line.strip()

            if not line:
                continue

            parts = line.split("|")

            if len(parts) != 6:
                print("Invalid history record:", line)
                continue

            date, vehicle_no, vehicle_type, entry, exit_time, fee = parts

            if date == today:
                try:
                    fee = int(fee)
                except ValueError:
                    print("Invalid fee in record:", line)
                    continue

                if vehicle_type == "CAR":
                    car_count += 1
                    car_collection += fee

                elif vehicle_type == "BIKE":
                    bike_count += 1
                    bike_collection += fee

    print("\n========== DAILY COLLECTION ==========")

    print("Date:", today)

    print("\nCAR DETAILS")
    print("Vehicles:", car_count)
    print("Collection: Rs.", car_collection)

    print("\nBIKE DETAILS")
    print("Vehicles:", bike_count)
    print("Collection: Rs.", bike_collection)

    print("\nTOTAL VEHICLES:", car_count + bike_count)
    print(
        "TOTAL COLLECTION: Rs.",
        car_collection + bike_collection
    )

    print("======================================")


def display_slots():
    print("\n========== CAR PARKING ==========")

    for slot, status in car_slots.items():
        print(slot, ":", status)

    print("\n========== BIKE PARKING ==========")

    for slot, status in bike_slots.items():
        print(slot, ":", status)

    total_slots = len(car_slots) + len(bike_slots)

    occupied_cars = sum(
        1 for status in car_slots.values()
        if status == "Occupied"
    )

    occupied_bikes = sum(
        1 for status in bike_slots.values()
        if status == "Occupied"
    )

    occupied_slots = occupied_cars + occupied_bikes

    print("\n========== PARKING SUMMARY ==========")

    print("Total slots:", total_slots)
    print("Occupied slots:", occupied_slots)
    print("Free slots:", total_slots - occupied_slots)


load_parked()

while True:
    print("\n========== MALL PARKING SYSTEM ==========")

    print("1. Vehicle Entry")
    print("2. Vehicle Exit")
    print("3. Search Vehicle")
    print("4. Display Slot Status")
    print("5. Daily Collection")
    print("6. Exit Program")

    choice = input("\nEnter your choice: ")

    if choice == "1":
        vehicle_entry()

    elif choice == "2":
        vehicle_exit()

    elif choice == "3":
        search_vehicle()

    elif choice == "4":
        display_slots()

    elif choice == "5":
        daily_collection()

    elif choice == "6":
        print("Thank you for using Mall Parking System!")
        break

    else:
        print("Invalid choice! Please try again.")
