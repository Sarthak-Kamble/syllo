from syllo_cli import storage

conn = storage.connect()
tables = [
    r["name"]
    for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
]
print("tables:", tables)
print("schema version:", conn.execute("PRAGMA user_version").fetchone()[0])