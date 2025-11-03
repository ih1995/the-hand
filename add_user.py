#!/usr/bin/env python3
import psycopg2
import getpass
from config import DB_HOST, DB_NAME, DB_USER, DB_PASS
import sys

def add_user():
    try:
        conn = psycopg2.connect(
            host=DB_HOST,
            dbname=DB_NAME,
            user=DB_USER,
            password=DB_PASS,
        )
        cur = conn.cursor()

        print("\n[>] Create local user on postgres database")

        try:
            username = input("[>] Enter new username : ").strip()
        except KeyboardInterrupt:
            print("\n[>] Operation cancelled by user.")
            sys.exit(0)

        if not username:
            print("[>] Username cannot be empty.")
            sys.exit(1)

        try:
            password = getpass.getpass("Enter password: ")
        except KeyboardInterrupt:
            print("\n[>] Operation cancelled by user.")
            sys.exit(0)

        if not password:
            print("[>] Password cannot be empty.")
            sys.exit(1)

        try:
            confirm = getpass.getpass("Confirm password: ")
        except KeyboardInterrupt:
            print("\n[>] Operation cancelled by user.")
            sys.exit(0)

        if password != confirm:
            print("[>] Passwords do not match.")
            sys.exit(1)

        cur.execute("INSERT INTO users (username, password) VALUES (%s, %s);", (username, password))
        conn.commit()

        print(f"[>] User '{username}' added successfully (password stored as plaintext).")

        cur.close()
        conn.close()

    except KeyboardInterrupt:
        print("\n[>] Operation cancelled by user.")
        sys.exit(0)

    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    add_user()
