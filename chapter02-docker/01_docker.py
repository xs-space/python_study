import pymysql

conn = pymysql.connect(
    host="192.168.29.101",
    port=9999,
    user="root",
    password="123456",
    database="mysql",
    charset="utf8mb4",
    cursorclass=pymysql.cursors.DictCursor,
)


cursor = conn.cursor()
cursor.execute("SELECT VERSION()")
print("Database version:", cursor.fetchone()["VERSION()"])

cursor.close()
conn.close()
print("Database connection closed.")
