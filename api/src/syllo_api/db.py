import libsql

from syllo_api.config import settings

def connect():
    """Open a Turso Cloud connection, so one per request is fines"""
    return libsql.connect(
        database = settings.turso_database_url,
        auth_token = settings.turso_auth_token
    )