# Railway Management System

A terminal-based railway reservation system built with Python and MySQL.

## Features

- Book train tickets with train validation
- Check whether a train is available on a selected journey date
- Show available trains between source and destination
- Show available destinations from a source station
- Browse train stations with search and pagination
- Check fares by class
- View and cancel bookings
- Log all SQL queries to a file

## Requirements

- Python 3
- MySQL Server
- Packages from `requirements.txt`

Install dependencies:

```bash
pip install -r requirements.txt
```

## Configuration

Create your local environment file from the example:

```bash
cp .env.example .env
```

Supported environment variables:

- `MYSQL_HOST`
- `MYSQL_PORT`
- `MYSQL_USER`
- `MYSQL_PASSWORD`
- `MYSQL_DATABASE`
- `TRAIN_CSV_PATH`
- `TRAIN_RUNNING_DAYS_PATH`
- `QUERY_LOG_PATH`

Example `.env` values:

```env
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=your_password_here
MYSQL_DATABASE=railway
TRAIN_CSV_PATH=Assets/Train_details.csv
TRAIN_RUNNING_DAYS_PATH=Assets/Train_running_days.csv
QUERY_LOG_PATH=logs/query.log
```

## Run

Start the application with:

```bash
python Main.py
```

On startup the app will:

1. Check MySQL connection
2. Create the database if it does not exist
3. Create required tables
4. Import train data from `Assets/Train_details.csv`
5. Ensure the `bookings` table has the latest columns such as `Journey_Date`

## Project Data Flow

Train search is done from MySQL, not directly from the CSV.

- `Assets/Train_details.csv` is used to initially load train data into the `train_info` table.
- Booking, fare search, available trains, station search, and booking lookup all run SQL queries on MySQL.
- `Assets/Train_running_days.csv` is used only for checking which weekdays a train runs on.

## Query Log

All SQL queries are logged to the path configured by `QUERY_LOG_PATH`.

Default log file:

```text
logs/query.log
```

The logger is implemented in [core/db.py](core/db.py).

## Train Running Days File

The app supports a CSV file for train running days:

```csv
Train_No,Running_Days
18107,MON,WED,FRI,SAT
18108,TUE,THU,SUN
```

Notes:

- Use weekday codes: `MON`, `TUE`, `WED`, `THU`, `FRI`, `SAT`, `SUN`
- `DAILY` is also supported
- If a train is not listed, the app currently treats it as available every day

## Main Menu

The CLI currently provides these options:

1. Book a Ticket
2. Cancel a Booking
3. Check Fares
4. Show my Bookings
5. Show Available Trains
6. Available Train Stations
7. Clear Screen
8. Menu
9. About
10. Exit

## Database Tables

### `train_info`

Stores station-by-station train route data imported from `Train_details.csv`.

### `bookings`

Stores ticket bookings, including:

- `Train_No`
- `Passenger_Name`
- `Mobile_No`
- `Passenger_Adhaar`
- `Journey_Date`
- `Date_Of_Booking`
- `Booking_ID`
- `Class`

## How To Add a New Column to the Database

This project already follows a simple pattern for schema changes.

### 1. Update fresh table creation

Add the new column inside `CreateTables()` in [core/Checks.py](core/Checks.py).

Example:

```python
cur.execute(
    "create table bookings (..., Journey_Date varchar(20) NOT NULL, ...);"
)
```

### 2. Add a migration for existing databases

If users already have a database, just changing `CreateTables()` is not enough.

Add a check inside `EnsureBookingSchema()` in [core/Checks.py](core/Checks.py) and run `ALTER TABLE` when the column is missing.

Example pattern:

```python
cur.execute("SHOW COLUMNS FROM bookings LIKE 'New_Column'")
result = cur.fetchone()

if result is None:
    cur.execute(
        "ALTER TABLE bookings ADD COLUMN New_Column varchar(50) NOT NULL DEFAULT ''"
    )
    db.commit()
```

### 3. Update queries that use the table

After adding a new column, update:

- `INSERT INTO bookings`
- `SELECT` queries in booking screens
- any display table headers in the CLI

Most booking-related queries live in [core/User_Functions.py](core/User_Functions.py).

### 4. Run the app again

When the app starts, `CheckDatabase()` runs automatically and applies the schema check.

## Important Files

- [Main.py](Main.py): app entry point
- [core/User_Functions.py](core/User_Functions.py): booking, fare, trains, stations, and bookings flow
- [core/Checks.py](core/Checks.py): database creation and schema checks
- [core/db.py](core/db.py): logged MySQL connection wrapper
- [core/config.py](core/config.py): environment-based configuration
- [core/InsertData.py](core/InsertData.py): CSV import into MySQL
- [core/Other.py](core/Other.py): menu, formatting, and pagination helpers

## Notes

- The project uses plain terminal formatting, not color styling.
- SQL queries are parameterized in most user-facing flows.
- Booking now stores both `Journey_Date` and `Date_Of_Booking`.
