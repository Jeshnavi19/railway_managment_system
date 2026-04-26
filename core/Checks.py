from mysql.connector.errors import ProgrammingError, Error
import core.InsertData as Insert
from core.config import get_mysql_database_name
from core.db import get_connection

def CheckDatabase():
    print("Checking Database Requirements..")

    db = get_connection(include_database=False)
    cur = db.cursor()
    result = None

    try:
        cur.execute("use {};".format(get_mysql_database_name()))
    except ProgrammingError:
        print("Database does not Exist!")
        result = False
    else:
        result = True

    if result is True:
        print("Database exists!")
        EnsureBookingSchema()
    else:
        print("Creating Database with the Required Tables..")
        print("Please be Patient!")
        cur.execute("create database {};".format(get_mysql_database_name()))
        cur.execute("use {};".format(get_mysql_database_name()))
        CreateTables()
        print("Database and Tables Created!")

    cur.close()
    db.close()


def CreateTables():
    db = get_connection()
    cur = db.cursor()

    cur.execute(
        "create table train_info (Train_No varchar(10) NOT NULL, Station_Code varchar(20) NOT NULL, Station_Name varchar(30) NOT NULL, Arrival_Time varchar(20) NOT NULL, Departure_Time varchar(20) NOT NULL, Distance varchar(10) NOT NULL, Source_Station_Code varchar(20) NOT NULL, Source_Station_Name varchar(70) NOT NULL, Destination_Station_Code varchar(20) NOT NULL, Destination_Station_Name varchar(60) NOT NULL);")

    cur.execute("create table bookings (Train_No int NOT NULL, Passenger_Name varchar(30) NOT NULL, Mobile_No varchar(10) NOT NULL, Passenger_Adhaar varchar(12) NOT NULL, Journey_Date varchar(20) NOT NULL, Date_Of_Booking varchar(20) NOT NULL, Booking_ID int NOT NULL, Class varchar(20) NOT NULL);")

    Insert.InsertDataTrain()

    cur.close()
    db.close()


def EnsureBookingSchema():
    db = get_connection()
    cur = db.cursor()

    try:
        cur.execute("SHOW COLUMNS FROM bookings LIKE 'Journey_Date'")
        result = cur.fetchone()

        if result is None:
            cur.execute(
                "ALTER TABLE bookings ADD COLUMN Journey_Date varchar(20) NOT NULL DEFAULT '' AFTER Passenger_Adhaar"
            )
            db.commit()
            print("Updated bookings table schema with Journey_Date.")
    finally:
        cur.close()
        db.close()


def CheckConnection():

    try:
        print("Checking the Connection to the MySQL Server..")
        connection = get_connection(include_database=False)
        if connection.is_connected():
            db_Info = connection.get_server_info()
            print("Connected to MySQL Server Version", db_Info)

    except Error as err:
        print("Error connecting to MySQL Server, Make sure the MySQL Server is running and then try again!")
        print("MySQL error:", getattr(err, "errno", "unknown"), getattr(err, "msg", str(err)))
        print("Exiting!")
        return False

    else:
        return True
