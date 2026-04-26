import csv
from core.config import get_train_csv_path
from core.db import get_connection

def InsertDataTrain():
    mn = get_connection()

    cur = mn.cursor()
    try:
        with open(get_train_csv_path(), newline="") as csv_data:
            csv_reader = csv.reader(csv_data, delimiter=",")
            for row in csv_reader:
                cur.execute(
                    'INSERT INTO train_info VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)', row)
    except FileNotFoundError:
        print("Please check whether the file is in the Assets Folder or update TRAIN_CSV_PATH in .env")
    finally:
        mn.commit()
        cur.close()
        mn.close()
