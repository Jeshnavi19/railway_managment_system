from time import sleep

import core.Checks as Check
import core.Other as Other
import core.User_Functions as User


connection_status = Check.CheckConnection()
if connection_status is False:
    quit()

Check.CheckDatabase()
Other.ClearScreen()

while True:
    Other.Menu()
    ans = input("Choose an Option Number: ").strip()

    if ans == "1":
        User.BookTrain()
    elif ans == "2":
        User.CancelBooking()
    elif ans == "3":
        User.CheckFare()
    elif ans == "4":
        User.ShowBookings()
    elif ans == "5":
        User.AvailableTrains()
    elif ans == "6":
        User.AvailableStations()
    elif ans == "7":
        Other.ClearScreen()
    elif ans == "8":
        continue
    elif ans == "9":
        Other.ClearScreen()
        Other.About()
    elif ans == "10":
        print("Closing all connections...")
        sleep(0.5)
        print("Thank you!")
        quit()
    else:
        print("Please enter a valid option number.")
