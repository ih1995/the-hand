import psycopg2
from config import DB_HOST, DB_NAME, DB_USER, DB_PASS
import sys

def delete_user():
    try:
        conn = psycopg2.connect(
            host=DB_HOST,
            dbname=DB_NAME,
            user=DB_USER,
            password=DB_PASS
        )
        cur = conn.cursor()

        print("\n[>] Delete local user from postgres database")
        print("[1] Delete ALL users from 'users' table")
        print("[2] Delete a specific user by username")

        try:
            choice = input("\n[?] Enter your choice (1 or 2) : ").strip()
        except KeyboardInterrupt:
            print("\n[>] Operation cancelled by user.")
            sys.exit(0)

        if choice == "1":
            try:
                confirm = input("[>] Are you sure you want to delete ALL users? (yes/no) : ").strip().lower()
            except KeyboardInterrupt:
                print("\n[>] Operation cancelled by user.")
                sys.exit(0)

            if confirm == "yes":
                cur.execute("DELETE FROM users;")
                conn.commit()
                print("[>] All users deleted successfully.")
            else:
                print("[>] Operation cancelled.")

        elif choice == "2":
            try:
                username = input("[>] Enter the username to delete: ").strip()
            except KeyboardInterrupt:
                print("\n[>] Operation cancelled by user.")
                sys.exit(0)

            if not username:
                print("[>] Username cannot be empty.")
            else:
                cur.execute("DELETE FROM users WHERE username = %s;", (username,))
                conn.commit()
                if cur.rowcount:
                    print(f"[>] User '{username}' deleted successfully.")
                else:
                    print(f"[>] No user found with username '{username}'.")

        else:
            print("[>] Invalid choice. Please enter 1 or 2.")

        cur.close()
        conn.close()

    except KeyboardInterrupt:
        print("\n[>] Operation cancelled by user.")
        sys.exit(0)

    except Exception as e:
        print(f"[>] Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    delete_user()
