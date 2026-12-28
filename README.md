# Mall Parking Management System

## Run the Streamlit app

1. Install the project dependencies:

   ```powershell
   python -m pip install -r requirements.txt
   ```

2. Configure MySQL using either environment variables (`MYSQL_HOST`, `MYSQL_USER`,
   `MYSQL_PASSWORD`, `MYSQL_DATABASE`, and `MYSQL_PORT`) or a local Streamlit secrets
   file at `.streamlit/secrets.toml`:

   ```toml
   [mysql]
   host = "localhost"
   user = "root"
   password = "your-local-database-password"
   database = "MallParkingDB"
   port = 3306
   ```

   The password is required. Do not commit the secrets file.

3. Start the dashboard:

   ```powershell
   streamlit run app.py
   ```

The app uses the existing `Vehicles`, `ParkingRecords`, and `ParkingSlots` tables.
It does not create, migrate, or seed database records.

## Existing command-line interface

The original menu remains available:

```powershell
python main.py
```

## Tests

Run the backend unit tests without connecting to MySQL:

```powershell
python -m unittest discover -s tests
```
