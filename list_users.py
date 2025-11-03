import psycopg2
from config import DB_HOST, DB_NAME, DB_USER, DB_PASS

def list_users():
    try:
        conn = psycopg2.connect(
            host=DB_HOST,
            dbname=DB_NAME,
            user=DB_USER,
            password=DB_PASS
        )
        cur = conn.cursor()
        cur.execute("SELECT username, password FROM users ORDER BY username;")
        rows = cur.fetchall()

        print("\n[>] List of all local user from postgres database")
        print("-" * 55)

        if not rows:
            print("[>] No users found in the database.")
        else:
            for uname, pwd in rows:
                print(f"[>] Username : {uname}")
                print(f"[>] Password : {pwd or '(null)'}\n")

        cur.close()
        conn.close()

    except Exception as e:
        print(f"[>] Error reading from database: {e}")

if __name__ == "__main__":
    list_users()
