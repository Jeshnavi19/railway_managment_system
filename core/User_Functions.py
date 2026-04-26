import datetime
import csv
import random
from pathlib import Path

from mysql.connector import DataError, Error

import core.Other as Other
from core.config import get_train_running_days_path
from core.db import get_connection


SLEEPER_CHARGE = 1.5
THIRD_AC_CHARGE = 2
SECOND_AC_CHARGE = 3
FIRST_AC_CHARGE = 4
PAGE_SIZE = 20
WEEKDAY_CODES = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"]
RUNNING_DAYS_CACHE = None


def _connect():
    return get_connection()


def _normalize_station_code(value):
    return value.strip().upper()


def _format_station(code, name):
    return f"{code} - {name}"


def _format_amount(amount):
    if float(amount).is_integer():
        return f"Rs. {int(amount)}"
    return f"Rs. {amount:.2f}"


def _get_class_multiplier(passenger_class):
    class_multipliers = {
        "Sleeper": SLEEPER_CHARGE,
        "AC-3": THIRD_AC_CHARGE,
        "AC-2": SECOND_AC_CHARGE,
        "AC-1": FIRST_AC_CHARGE,
    }
    return class_multipliers[passenger_class]


def _prompt_yes_no(message):
    while True:
        answer = input(message).strip()
        if answer in ["Y", "y"]:
            return True
        if answer in ["N", "n"]:
            return False
        print("Please enter either Y or N.")


def _prompt_journey_date(prompt_text="Journey Date (YYYY-MM-DD): ", allow_back=False):
    current_date = datetime.date.today()
    max_date = current_date + datetime.timedelta(days=120)

    while True:
        date_text = input(prompt_text).strip()

        if allow_back and date_text.lower() in ["b", "back"]:
            return None

        try:
            journey_date = datetime.datetime.strptime(date_text, "%Y-%m-%d").date()
        except ValueError:
            print("Please enter the date in YYYY-MM-DD format.")
            continue

        if journey_date < current_date or journey_date > max_date:
            print(
                "Please enter a valid date within the next 120 days "
                f"({current_date} to {max_date})."
            )
            continue

        return journey_date


def _prompt_available_travel_date(train_no):
    print("Type 'back' to cancel booking.")

    while True:
        journey_date = _prompt_journey_date(
            "On which date do you want to travel (YYYY-MM-DD): ",
            allow_back=True,
        )

        if journey_date is None:
            return None

        if _train_runs_on_date(train_no, journey_date):
            return journey_date

        print("Train is not available on this date. Enter another date or type 'back' to cancel booking.")


def _prompt_journey_date_option():
    today = datetime.date.today()
    next_week = today + datetime.timedelta(days=6)

    print("Choose Date Option:")
    print("1. Show next 7 days trains")
    print("2. Custom date")

    while True:
        choice = input("Enter option number: ").strip()

        if choice == "1":
            dates = [today + datetime.timedelta(days=offset) for offset in range(7)]
            return {
                "label": f"Next 7 days ({today} to {next_week})",
                "dates": dates,
            }

        if choice == "2":
            custom_date = _prompt_journey_date()
            return {
                "label": str(custom_date),
                "dates": [custom_date],
            }

        print("Please enter 1 or 2.")


def _prompt_mobile_number():
    while True:
        mobile = input("Enter your Mobile Number: ").strip()
        if not mobile.isdigit() or len(mobile) != 10 or mobile == "0000000000":
            print("Please enter a valid 10 digit mobile number.")
            continue
        return mobile


def _prompt_adhaar_number():
    while True:
        adhaar = input("Enter your Adhaar Number: ").strip()
        if not adhaar.isdigit() or len(adhaar) != 12 or adhaar == "000000000000":
            print("Please enter a valid 12 digit Adhaar number.")
            continue
        return adhaar


def _prompt_name():
    while True:
        name = input("Enter your Name: ").strip()
        if not name:
            print("Please enter a name.")
            continue
        if len(name) > 30:
            print("Name too long. Please keep it within 30 characters.")
            continue
        return name


def _prompt_booking_class():
    class_options = {
        "1": "Sleeper",
        "2": "AC-1",
        "3": "AC-2",
        "4": "AC-3",
        "sleeper": "Sleeper",
        "ac-1": "AC-1",
        "ac-2": "AC-2",
        "ac-3": "AC-3",
    }

    print("Choose Class:")
    print("1. Sleeper")
    print("2. AC-1")
    print("3. AC-2")
    print("4. AC-3")

    while True:
        choice = input("Enter class name or option number: ").strip().lower()
        selected_class = class_options.get(choice)
        if selected_class:
            return selected_class
        print("Please choose one of the listed class options.")


def _fetch_station(cur, station_code):
    cur.execute(
        """
        SELECT DISTINCT Station_Code, Station_Name
        FROM train_info
        WHERE UPPER(Station_Code) = %s
        LIMIT 1
        """,
        (station_code,),
    )
    return cur.fetchone()


def _prompt_station(cur, prompt_text):
    while True:
        station_code = _normalize_station_code(input(prompt_text))
        if not station_code:
            print("Please enter a station code.")
            continue

        station = _fetch_station(cur, station_code)
        if station:
            return station

        print("Station code not found. Use 'Available Train Stations' to search station codes.")


def _fetch_available_destinations(cur, source_code):
    cur.execute(
        """
        SELECT DISTINCT destination.Station_Code, destination.Station_Name
        FROM train_info source
        JOIN train_info destination
          ON source.Train_No = destination.Train_No
         AND CAST(source.Distance AS UNSIGNED) < CAST(destination.Distance AS UNSIGNED)
        WHERE UPPER(source.Station_Code) = %s
        ORDER BY destination.Station_Code, destination.Station_Name
        """,
        (source_code,),
    )
    return cur.fetchall()


def _destination_is_reachable(cur, source_code, destination_code):
    cur.execute(
        """
        SELECT 1
        FROM train_info source
        JOIN train_info destination
          ON source.Train_No = destination.Train_No
         AND CAST(source.Distance AS UNSIGNED) < CAST(destination.Distance AS UNSIGNED)
        WHERE UPPER(source.Station_Code) = %s
          AND UPPER(destination.Station_Code) = %s
        LIMIT 1
        """,
        (source_code, destination_code),
    )
    return cur.fetchone() is not None


def _prompt_destination(cur, source_station):
    source_code = source_station[0]

    while True:
        destination_station = _prompt_station(cur, "To (station code): ")
        destination_code = destination_station[0]

        if destination_code == source_code:
            print("Source and destination cannot be the same.")
            continue

        if _destination_is_reachable(cur, source_code, destination_code):
            return destination_station

        print("No trains are available for the selected source and destination.")


def _fetch_available_trains(cur, source_code, destination_code):
    cur.execute(
        """
        SELECT DISTINCT
            source.Train_No,
            CONCAT(source.Station_Code, ' - ', source.Station_Name),
            source.Departure_Time,
            CONCAT(destination.Station_Code, ' - ', destination.Station_Name),
            destination.Arrival_Time,
            CAST(destination.Distance AS UNSIGNED) - CAST(source.Distance AS UNSIGNED),
            CONCAT(source.Source_Station_Code, ' - ', source.Source_Station_Name),
            CONCAT(source.Destination_Station_Code, ' - ', source.Destination_Station_Name)
        FROM train_info source
        JOIN train_info destination
          ON source.Train_No = destination.Train_No
         AND CAST(source.Distance AS UNSIGNED) < CAST(destination.Distance AS UNSIGNED)
        WHERE UPPER(source.Station_Code) = %s
          AND UPPER(destination.Station_Code) = %s
        ORDER BY source.Train_No, source.Departure_Time
        """,
        (source_code, destination_code),
    )
    return cur.fetchall()


def _fetch_train_summary(cur, train_no):
    cur.execute(
        """
        SELECT Train_No, Source_Station_Code, Source_Station_Name,
               Destination_Station_Code, Destination_Station_Name
        FROM train_info
        WHERE Train_No = %s
        LIMIT 1
        """,
        (str(train_no),),
    )
    return cur.fetchone()


def _normalize_day_token(value):
    cleaned_value = value.strip().upper()
    aliases = {
        "MONDAY": "MON",
        "TUESDAY": "TUE",
        "WEDNESDAY": "WED",
        "THURSDAY": "THU",
        "FRIDAY": "FRI",
        "SATURDAY": "SAT",
        "SUNDAY": "SUN",
    }
    return aliases.get(cleaned_value, cleaned_value)


def _load_running_days():
    global RUNNING_DAYS_CACHE

    if RUNNING_DAYS_CACHE is not None:
        return RUNNING_DAYS_CACHE

    RUNNING_DAYS_CACHE = {}
    file_path = get_train_running_days_path()

    if not Path(file_path).exists():
        return RUNNING_DAYS_CACHE

    try:
        with open(file_path, newline="", encoding="utf-8") as csv_file:
            csv_reader = csv.reader(csv_file)
            for row in csv_reader:
                if len(row) < 2:
                    continue

                train_no = row[0].strip()
                if not train_no or train_no.lower() == "train_no":
                    continue

                raw_days = ",".join(row[1:]).replace("|", ",").replace("/", ",")
                day_tokens = {
                    _normalize_day_token(value)
                    for value in raw_days.split(",")
                    if value.strip()
                }

                if "ALL" in day_tokens or "DAILY" in day_tokens:
                    RUNNING_DAYS_CACHE[train_no] = set(WEEKDAY_CODES)
                else:
                    valid_days = {day for day in day_tokens if day in WEEKDAY_CODES}
                    if valid_days:
                        RUNNING_DAYS_CACHE[train_no] = valid_days
    except OSError:
        RUNNING_DAYS_CACHE = {}

    return RUNNING_DAYS_CACHE


def _train_runs_on_date(train_no, journey_date):
    running_days = _load_running_days()
    train_days = running_days.get(str(train_no))

    if train_days is None:
        return True

    return WEEKDAY_CODES[journey_date.weekday()] in train_days


def _build_train_rows_for_dates(trains, journey_dates):
    rows = []

    for journey_date in journey_dates:
        for (
            train_no,
            boarding_station,
            departure_time,
            arrival_station,
            arrival_time,
            distance,
            route_start,
            route_end,
        ) in trains:
            if not _train_runs_on_date(train_no, journey_date):
                continue

            rows.append(
                (
                    str(journey_date),
                    train_no,
                    boarding_station,
                    departure_time,
                    arrival_station,
                    arrival_time,
                    f"{distance} km",
                    f"{route_start} -> {route_end}",
                )
            )

    return rows


def _fetch_train_distance(cur, train_no):
    cur.execute(
        """
        SELECT MAX(CAST(Distance AS UNSIGNED))
        FROM train_info
        WHERE Train_No = %s
        """,
        (str(train_no),),
    )
    result = cur.fetchone()
    return result[0] if result and result[0] is not None else 0


def _prompt_train_number(cur):
    while True:
        train_no = input("Train Number: ").strip()

        if train_no.lower() in ["b", "back"]:
            return None, None

        if not train_no.isdigit():
            print("Please enter a valid train number or type 'back' to return.")
            continue

        summary = _fetch_train_summary(cur, train_no)
        if summary is None:
            print("Train number not found. Type 'back' to return or try another train number.")
            continue

        return train_no, summary


def _generate_booking_id(cur):
    cur.execute("SELECT Booking_ID FROM bookings")
    used_ids = {row[0] for row in cur.fetchall()}

    booking_id = random.randint(1, 10000)
    while booking_id in used_ids:
        booking_id = random.randint(1, 10000)

    return booking_id


def AvailableStations():
    mn = _connect()
    cur = mn.cursor()

    try:
        while True:
            Other.print_heading("Available Train Stations")
            print("Enter a station code or station name to search.")
            print("Press Enter to browse all stations.")
            search_text = input("Search: ").strip()

            if search_text:
                like_value = f"%{search_text}%"
                cur.execute(
                    """
                    SELECT DISTINCT Station_Code, Station_Name
                    FROM train_info
                    WHERE UPPER(Station_Code) LIKE UPPER(%s)
                       OR UPPER(Station_Name) LIKE UPPER(%s)
                    ORDER BY Station_Code, Station_Name
                    """,
                    (like_value, like_value),
                )
            else:
                cur.execute(
                    """
                    SELECT DISTINCT Station_Code, Station_Name
                    FROM train_info
                    ORDER BY Station_Code, Station_Name
                    """
                )

            stations = cur.fetchall()
            Other.paginate_table(
                "Available Train Stations",
                ["Station Code", "Station Name"],
                stations,
                page_size=PAGE_SIZE,
            )

            while True:
                print("1. Search again")
                print("2. Back")
                next_step = input("Choose an option: ").strip()
                if next_step == "1":
                    break
                if next_step == "2":
                    return
                print("Please enter 1 or 2.")
    finally:
        cur.close()
        mn.close()


def AvailableTrains():
    mn = _connect()
    cur = mn.cursor()

    try:
        Other.print_heading("Show Available Trains")
        print("Search by entering the station codes.")
        source_station = _prompt_station(cur, "From (station code): ")
        destinations = _fetch_available_destinations(cur, source_station[0])

        if not destinations:
            print("No onward destinations found for the selected source station.")
            return

        show_destinations = _prompt_yes_no(
            f"Show available destinations from {source_station[0]} (Y/N): "
        )
        if show_destinations:
            Other.paginate_table(
                f"Available Destinations from {source_station[0]}",
                ["Station Code", "Station Name"],
                destinations,
                page_size=PAGE_SIZE,
            )

        destination_station = _prompt_destination(cur, source_station)
        journey_date_selection = _prompt_journey_date_option()
        trains = _fetch_available_trains(cur, source_station[0], destination_station[0])
        rows = _build_train_rows_for_dates(trains, journey_date_selection["dates"])

        Other.paginate_table(
            f"Available Trains for {journey_date_selection['label']}",
            ["Date", "Train No", "Boarding", "Departure", "Destination", "Arrival", "Distance", "Route"],
            rows,
            page_size=PAGE_SIZE,
        )
    finally:
        cur.close()
        mn.close()


def CheckFare():
    mn = _connect()
    cur = mn.cursor()

    try:
        Other.print_heading("Check Fares")
        print("Search by entering the station codes.")
        source_station = _prompt_station(cur, "From (station code): ")
        if not _fetch_available_destinations(cur, source_station[0]):
            print("No onward destinations found for the selected source station.")
            return
        destination_station = _prompt_destination(cur, source_station)
        trains = _fetch_available_trains(cur, source_station[0], destination_station[0])

        fare_rows = [
            (
                train_no,
                f"{distance} km",
                _format_amount(distance * SLEEPER_CHARGE),
                _format_amount(distance * THIRD_AC_CHARGE),
                _format_amount(distance * SECOND_AC_CHARGE),
                _format_amount(distance * FIRST_AC_CHARGE),
            )
            for train_no, _, _, _, _, distance, _, _ in trains
        ]

        Other.paginate_table(
            "Fare Details",
            ["Train No", "Distance", "Sleeper", "AC-3", "AC-2", "AC-1"],
            fare_rows,
            page_size=PAGE_SIZE,
        )
    finally:
        cur.close()
        mn.close()


def ShowBookings():
    mn = _connect()
    cur = mn.cursor()

    try:
        mobile_no = _prompt_mobile_number()
        cur.execute(
            """
            SELECT Train_No, Passenger_Name, Mobile_No, Passenger_Adhaar,
                   Journey_Date, Date_Of_Booking, Booking_ID, Class
            FROM bookings
            WHERE Mobile_No = %s
            ORDER BY Booking_ID
            """,
            (mobile_no,),
        )
        result = cur.fetchall()

        Other.paginate_table(
            "My Bookings",
            [
                "Train No",
                "Passenger Name",
                "Mobile No",
                "Passenger Adhaar",
                "Journey Date",
                "Booked On",
                "Booking ID",
                "Class",
            ],
            result,
            page_size=PAGE_SIZE,
        )
    finally:
        cur.close()
        mn.close()


def BookTrain():
    mn = _connect()
    cur = mn.cursor()

    try:
        Other.print_heading("Book a Ticket")
        print("Use 'Show Available Trains' to confirm the train number before booking.")
        print("Type 'back' to return to the main menu.")

        train_no, summary = _prompt_train_number(cur)
        if train_no is None:
            print("Booking cancelled.")
            return

        journey_date = _prompt_available_travel_date(train_no)
        if journey_date is None:
            print("Booking cancelled.")
            return

        Other.print_table(
            ["Train No", "Source", "Destination"],
            [
                (
                    summary[0],
                    _format_station(summary[1], summary[2]),
                    _format_station(summary[3], summary[4]),
                )
            ],
        )

        name = _prompt_name()
        mobile = _prompt_mobile_number()
        adhaar = _prompt_adhaar_number()
        passenger_class = _prompt_booking_class()
        distance = _fetch_train_distance(cur, train_no)
        fare = distance * _get_class_multiplier(passenger_class)
        booking_id = _generate_booking_id(cur)
        booking_time = datetime.datetime.now().strftime("%d-%m-%Y %H:%M:%S")

        Other.print_table(
            ["Field", "Value"],
            [
                ("Train No", train_no),
                ("Passenger Name", name),
                ("Mobile No", mobile),
                ("Passenger Adhaar", adhaar),
                ("Class", passenger_class),
                ("Journey Date", str(journey_date)),
                ("Journey Distance", f"{distance} km"),
                ("Ticket Fare", _format_amount(fare)),
                ("Booking ID", booking_id),
                ("Booked On", booking_time),
            ],
        )

        if not _prompt_yes_no("Are you sure you want to book this ticket (Y/N): "):
            print("Booking cancelled.")
            return

        if not _prompt_yes_no("Is payment done (Y/N): "):
            print("Booking stopped because payment is not completed.")
            return

        try:
            cur.execute(
                """
                INSERT INTO bookings
                (Train_No, Passenger_Name, Mobile_No, Passenger_Adhaar,
                 Journey_Date, Date_Of_Booking, Booking_ID, Class)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    int(train_no),
                    name,
                    mobile,
                    adhaar,
                    str(journey_date),
                    booking_time,
                    booking_id,
                    passenger_class,
                ),
            )
            mn.commit()
        except (DataError, Error):
            print("Error while booking the ticket.")
            return

        print(f"Successfully booked. Your booking ID is {booking_id}.")
    finally:
        cur.close()
        mn.close()


def CancelBooking():
    mn = _connect()
    cur = mn.cursor()

    try:
        print("Use 'Show my Bookings' to find the booking ID you want to cancel.")

        while True:
            unique_id = input("Enter the Booking ID: ").strip()
            if not unique_id.isdigit():
                print("Please enter a valid booking ID.")
                continue

            booking_id = int(unique_id)
            if booking_id < 1 or booking_id > 10000:
                print("Booking ID out of range.")
                continue

            cur.execute(
                """
                SELECT Train_No, Passenger_Name, Mobile_No, Passenger_Adhaar,
                       Journey_Date, Date_Of_Booking, Booking_ID, Class
                FROM bookings
                WHERE Booking_ID = %s
                """,
                (booking_id,),
            )
            result = cur.fetchall()

            if not result:
                print("No booking found for the provided ID.")
                return

            Other.print_table(
                [
                    "Train No",
                    "Passenger Name",
                    "Mobile No",
                    "Passenger Adhaar",
                    "Journey Date",
                    "Booked On",
                    "Booking ID",
                    "Class",
                ],
                result,
            )

            if not _prompt_yes_no("Are you sure you want to cancel this booking (Y/N): "):
                print("Cancellation stopped.")
                return

            cur.execute("DELETE FROM bookings WHERE Booking_ID = %s", (booking_id,))
            mn.commit()
            print("Booking cancelled successfully.")
            return
    finally:
        cur.close()
        mn.close()
