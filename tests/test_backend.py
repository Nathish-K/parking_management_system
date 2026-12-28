import os
import unittest
from datetime import datetime, timedelta
from unittest.mock import patch

from db_connection import _connection_settings
from main import ParkingLot, create_password_hash, verify_password


class FakeCursor:
    def __init__(self, row):
        self.row = row
        self.statements = []
        self.closed = False

    def execute(self, statement, params=None):
        self.statements.append((statement, params))

    def fetchone(self):
        return self.row

    def close(self):
        self.closed = True


class FakeConnection:
    def __init__(self, row):
        self.test_cursor = FakeCursor(row)
        self.cursor_options = None
        self.committed = False
        self.rolled_back = False
        self.closed = False

    def cursor(self, **kwargs):
        self.cursor_options = kwargs
        return self.test_cursor

    def start_transaction(self):
        pass

    def commit(self):
        self.committed = True

    def rollback(self):
        self.rolled_back = True

    def close(self):
        self.closed = True


class ParkingLotTests(unittest.TestCase):
    def setUp(self):
        self.parking = ParkingLot()

    def test_registration_validation_normalizes_case_and_rejects_non_ascii(self):
        self.assertTrue(self.parking.validate_vehicle(" tn35an7843 "))
        self.assertTrue(self.parking.validate_vehicle("KA03EF3333"))
        self.assertFalse(self.parking.validate_vehicle("TN35AÑ7843"))
        self.assertFalse(self.parking.validate_vehicle("TN35AN784"))

    def test_password_hash_verification(self):
        password_hash = create_password_hash("secure-pass")
        self.assertTrue(verify_password("secure-pass", password_hash))
        self.assertFalse(verify_password("incorrect", password_hash))

    def test_parking_fee_rounds_up_by_vehicle_type(self):
        self.assertEqual(
            self.parking.calculate_parking_fee("CAR", timedelta(minutes=1)),
            (1, 30),
        )
        self.assertEqual(
            self.parking.calculate_parking_fee("CAR", timedelta(hours=1, seconds=1)),
            (2, 50),
        )
        self.assertEqual(
            self.parking.calculate_parking_fee("BIKE", timedelta(hours=2)),
            (2, 15),
        )

    def test_invalid_exit_password_does_not_update_or_commit_exit(self):
        connection = FakeConnection(
            {
                "RecordID": 3,
                "SlotID": "C02",
                "EntryTime": datetime.now(),
                "VehicleNo": "TN35AN7843",
                "VehicleType": "CAR",
                "PasswordHash": create_password_hash("right-password"),
            }
        )
        with patch.object(self.parking, "connect", return_value=connection):
            result = self.parking.attempt_vehicle_exit("TN35AN7843", "wrong-password")

        self.assertEqual(result["status"], "invalid_password")
        self.assertTrue(connection.rolled_back)
        self.assertFalse(connection.committed)
        self.assertTrue(connection.test_cursor.closed)
        self.assertTrue(connection.closed)
        self.assertEqual(len(connection.test_cursor.statements), 1)

    def test_authenticated_exit_returns_receipt_and_commits(self):
        connection = FakeConnection(
            {
                "RecordID": 3,
                "SlotID": "C02",
                "EntryTime": datetime.now() - timedelta(minutes=30),
                "VehicleNo": "TN35AN7843",
                "VehicleType": "CAR",
                "PasswordHash": create_password_hash("right-password"),
            }
        )
        with patch.object(self.parking, "connect", return_value=connection):
            result = self.parking.attempt_vehicle_exit(
                "TN35AN7843", "right-password"
            )

        self.assertEqual(result["status"], "success")
        self.assertEqual(result["fee"], 30)
        self.assertNotIn("PasswordHash", result)
        self.assertTrue(connection.committed)
        self.assertFalse(connection.rolled_back)
        self.assertEqual(len(connection.test_cursor.statements), 3)

    def test_invalid_entry_does_not_open_database_connection(self):
        with patch.object(self.parking, "connect") as connect:
            result = self.parking.vehicle_entry_data(
                "invalid", "CAR", "password", "password"
            )

        self.assertFalse(result["success"])
        connect.assert_not_called()

    def test_mysql_environment_variables_override_connection_defaults(self):
        variables = {
            "MYSQL_HOST": "db.example.test",
            "MYSQL_USER": "parking_test",
            "MYSQL_PASSWORD": "unit-test-password",
            "MYSQL_DATABASE": "ParkingTest",
            "MYSQL_PORT": "3307",
        }
        with patch.dict(os.environ, variables):
            settings = _connection_settings()

        self.assertEqual(settings["host"], "db.example.test")
        self.assertEqual(settings["user"], "parking_test")
        self.assertEqual(settings["password"], "unit-test-password")
        self.assertEqual(settings["database"], "ParkingTest")
        self.assertEqual(settings["port"], 3307)


if __name__ == "__main__":
    unittest.main()
