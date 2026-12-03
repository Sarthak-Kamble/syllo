from syllo_api.db import connect

conn = connect()

conn.execute(
    "CREATE TABLE IF NOT EXISTS connection_test (id INTEGER PRIMARY KEY, msg TEXT)"
)

conn.execute(
    "INSERT INTO connection_test (msg) VALUES (?)",
    ("hello from syllo",)
)

conn.commit()

cursor = conn.execute("SELECT id, msg FROM connection_test")

rows = cursor.fetchall()

for row in rows:
    print(row)

conn.close()