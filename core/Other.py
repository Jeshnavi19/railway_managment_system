import math
import os
import time


CLEAR_COMMAND = "cls" if os.name == "nt" else "clear"


def About():
    with open("README.md", encoding="utf-8") as file:
        data = file.read()
        print(data)


def ClearScreen(wait_seconds=0.5):
    print("Clearing screen...")
    time.sleep(wait_seconds)
    os.system(CLEAR_COMMAND)


def _to_text(value):
    if value is None:
        return ""
    return str(value)


def build_table(headers, rows):
    string_rows = [[_to_text(value) for value in row] for row in rows]
    widths = [len(_to_text(header)) for header in headers]

    for row in string_rows:
        for index, value in enumerate(row):
            widths[index] = max(widths[index], len(value))

    border = "+-" + "-+-".join("-" * width for width in widths) + "-+"
    header_row = "| " + " | ".join(
        _to_text(header).ljust(widths[index]) for index, header in enumerate(headers)
    ) + " |"

    lines = [border, header_row, border]
    for row in string_rows:
        lines.append(
            "| "
            + " | ".join(value.ljust(widths[index]) for index, value in enumerate(row))
            + " |"
        )
    lines.append(border)
    return "\n".join(lines)


def print_table(headers, rows):
    print(build_table(headers, rows))


def print_heading(title):
    line = "=" * max(len(title), 36)
    print(line)
    print(title)
    print(line)


def paginate_table(title, headers, rows, page_size=20):
    if not rows:
        if title:
            print_heading(title)
        print("No records found.")
        return

    total_pages = math.ceil(len(rows) / page_size)
    page = 0

    while True:
        start_index = page * page_size
        end_index = start_index + page_size
        page_rows = rows[start_index:end_index]

        if title:
            print_heading(f"{title} (Page {page + 1} of {total_pages})")
        else:
            print_heading(f"Page {page + 1} of {total_pages}")

        print_table(headers, page_rows)

        if end_index >= len(rows):
            return

        while True:
            print("1. More")
            print("2. Back")
            choice = input("Choose an option: ").strip()

            if choice == "1":
                page += 1
                break

            if choice == "2":
                return

            print("Please enter 1 or 2.")


def Menu(answer="Yes"):
    if answer in ["Yes", "Y"]:
        print_heading("WELCOME TO RAILWAY RESERVATION SYSTEM")
        print("1. Book a Ticket")
        print("2. Cancel a Booking")
        print("3. Check Fares")
        print("4. Show my Bookings")
        print("5. Show Available Trains")
        print("6. Available Train Stations")
        print("7. Clear Screen")
        print("8. Menu")
        print("9. About")
        print("10. Exit")
