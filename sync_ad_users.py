# Standard Library imports # ----------------------------------------------------------------------------------------------------------- #

# Third‑party imports # ---------------------------------------------------------------------------------------------------------------- #
from ldap3 import Server, Connection, ALL
import psycopg2

# Standard Library imports # ----------------------------------------------------------------------------------------------------------- #
import traceback
import secrets
import string

# Local project imports # -------------------------------------------------------------------------------------------------------------- #
from config import (
    DB_HOST, DB_NAME, DB_USER, DB_PASS,
    AD_SERVER, AD_PORT, AD_USERNAME, AD_PASSWORD,
    AD_DOMAIN, BASE_DN, AD_FILTER, AUTH_MODE
)

if AUTH_MODE.upper() != "AD":
    print("sync_ad_users skipped — AUTH_MODE is LOCAL.")
    exit(0)

def generate_random_password(length=16):
    chars = string.ascii_letters + string.digits + string.punctuation
    return ''.join(secrets.choice(chars) for _ in range(length))

def get_db_connection():
    return psycopg2.connect(
        host=DB_HOST,
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASS
    )

try:
    server = Server(AD_SERVER, port=AD_PORT, use_ssl=True, get_info=ALL)
    conn = Connection(
        server,
        user=f"{AD_USERNAME}@{AD_DOMAIN}",
        password=AD_PASSWORD,
        authentication="SIMPLE"
    )

    if not conn.bind():
        print(f"Bind failed: {conn.result}")
        exit(1)

    conn.search(
        BASE_DN,
        '(objectClass=user)',
        attributes=['sAMAccountName', 'mail', 'displayName']
    )

    print(f"Found {len(conn.entries)} users in AD")

    db_conn = get_db_connection()
    cur = db_conn.cursor()

    for entry in conn.entries:
        username = entry.sAMAccountName.value
        if not username:
            continue

        email = entry.mail.value if entry.mail else None
        display_name = entry.displayName.value if entry.displayName else None

        random_password = generate_random_password()
        cur.execute("SELECT id FROM users WHERE username=%s", (username,))
        if not cur.fetchone():
            print(f"Adding user: {username}")
            cur.execute("""
                INSERT INTO users (username, password)
                VALUES (%s, %s)
            """, (username, random_password))

    db_conn.commit()
    cur.close()
    db_conn.close()
    conn.unbind()

    print("User import from AD completed.")

except Exception:
    print(f"Error: {traceback.format_exc()}")
