# Standard Library imports # ----------------------------------------------------------------------------------------------------------- #
import random
import threading
import time
import subprocess
from urllib.parse import urlencode

# Third‑party imports # ---------------------------------------------------------------------------------------------------------------- #
from flask import Flask, request, render_template, session, redirect, url_for, jsonify
from ldap3 import Server, Connection, ALL
import psycopg2

# Local imports # ---------------------------------------------------------------------------------------------------------------------- #
import sql
from config import (
    DB_HOST, DB_NAME, DB_USER, DB_PASS,
    APP_SECRET_KEY, AD_SERVER, AD_PORT, AD_DOMAIN,
    ADMIN_USERS, AUTH_MODE,
    APP_HOST, APP_PORT, APP_DEBUG
)

app = Flask(__name__)
app.secret_key = "mysecretkey"

def get_db_connection():
    return psycopg2.connect(
        host=DB_HOST,
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASS
    )

def check_login(username, password):
    conn_db = get_db_connection()
    cur = conn_db.cursor()
    # cur.execute("SELECT id FROM users WHERE username=%s", (username,))
    cur.execute("SELECT id, password FROM users WHERE username=%s", (username,))
    row = cur.fetchone()
    cur.close()
    conn_db.close()

    if not row:
        return None
    
    user_id, db_password = row
    if AUTH_MODE.upper() == "LOCAL":

        if password == db_password:
            return (user_id,)
        else:
            return None

    elif AUTH_MODE.upper() == "AD":
        from ldap3 import Server, Connection, ALL
        server = Server(AD_SERVER, port=AD_PORT, use_ssl=True, get_info=ALL)
        conn_ad = Connection(
            server,
            user=f"{username}@{AD_DOMAIN}",
            password=password,
            authentication="SIMPLE"
        )

        if conn_ad.bind():
            conn_ad.unbind()
            return (user_id,)
        else:
            return None
    else:
        raise ValueError("Invalid AUTH_MODE setting in config.py. Must be 'AD' or 'LOCAL'.")

def get_user_pms(user_id):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT h.id, u.username AS owner,
               h.hand_title, h.hand_url, h.hand_username, h.hand_password
        FROM hand_data h
        JOIN users u ON u.id = h.user_id
        WHERE h.user_id = %s OR h.second_owner_id = %s
        ORDER BY h.id
    """, (user_id, user_id))
    res = cur.fetchall()
    cur.close()
    conn.close()
    return res

def get_shared_records_for_user(user_id):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT p.id, p.hand_title, p.hand_url, p.hand_username, p.hand_password,
               u.username AS shared_by, s.access_level
        FROM hand_shares s
        JOIN hand_data p ON p.id = s.hand_id
        JOIN users u ON u.id = s.owner_id
        WHERE s.shared_with_id = %s
    """, (user_id,))
    res = cur.fetchall()
    cur.close()
    conn.close()
    return res

def get_hand_record(record_id):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT id, user_id, hand_title, hand_url, hand_username, hand_password FROM hand_data WHERE id=%s", (record_id,))
    res = cur.fetchone()
    cur.close()
    conn.close()
    return res

def get_share_access(record_id, user_id):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT access_level FROM hand_shares WHERE hand_id=%s AND shared_with_id=%s", (record_id, user_id))
    res = cur.fetchone()
    cur.close()
    conn.close()
    return res[0] if res else None

def update_hand_record(record_id, title, url, uname, pwd):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("UPDATE hand_data SET hand_title=%s, hand_url=%s, hand_username=%s, hand_password=%s WHERE id=%s",
                (title, url, uname, pwd, record_id))
    conn.commit()
    cur.close()
    conn.close()

def insert_hand_record(user_id, title, url, uname, pwd):
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("SELECT id FROM users WHERE username=%s", ('admin',))
    admin_row = cur.fetchone()
    if not admin_row:
        raise Exception("Admin user not found in users table.")
    admin_id = admin_row[0]

    cur.execute("""
        INSERT INTO hand_data (user_id, second_owner_id, hand_title, hand_url, hand_username, hand_password)
        VALUES (%s, %s, %s, %s, %s, %s)
    """, (user_id, admin_id, title, url, uname, pwd))

    conn.commit()
    cur.close()
    conn.close()

def share_hand_record(hand_id, owner_id, target_user_id, access_level):
    conn = get_db_connection()
    cur = conn.cursor()
    
    cur.execute("""
        SELECT id FROM hand_shares
        WHERE hand_id=%s AND owner_id=%s AND shared_with_id=%s
    """, (hand_id, owner_id, target_user_id))
    existing = cur.fetchone()
    
    if existing:
        cur.execute("""
            UPDATE hand_shares
            SET access_level=%s
            WHERE id=%s
        """, (access_level, existing[0]))
    else:
        cur.execute("""
            INSERT INTO hand_shares (hand_id, owner_id, shared_with_id, access_level)
            VALUES (%s, %s, %s, %s)
        """, (hand_id, owner_id, target_user_id, access_level))
    
    conn.commit()
    cur.close()
    conn.close()

def delete_hand_record(record_id, user_id):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM hand_data WHERE id=%s AND user_id=%s", (record_id, user_id))
    conn.commit()
    cur.close()
    conn.close()

def unshare_hand_record(hand_id, target_user_id):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        DELETE FROM hand_shares
        WHERE hand_id = %s AND shared_with_id = %s
    """, (hand_id, target_user_id))
    conn.commit()
    cur.close()
    conn.close()

def get_shared_users_for_record(record_id):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT u.username, s.access_level, u.id
        FROM hand_shares s
        JOIN users u ON u.id = s.shared_with_id
        WHERE s.hand_id = %s
    """, (record_id,))
    res = cur.fetchall()
    cur.close()
    conn.close()
    return res

def run_sync_task():
    while True:
        try:
            subprocess.run(["python3", "sync_ad_users.py"])
        except Exception as e:
            print(f"Error running sync_ad_users.py: {e}")
        time.sleep(30)

# Routes # ----------------------------------------------------------------------------------------------------------------------------- #
@app.route("/")
def index():
    images = ["7.jpg"]

    prev_image = session.get("last_image")
    available_images = [img for img in images if img != prev_image] or images
    selected_image = random.choice(available_images)

    session["last_image"] = selected_image
    return render_template("landing.html", image_filename=selected_image)

@app.route('/')
def landing():
    if 'user_id' in session:
        return redirect(url_for('hand_records'))
    return render_template('landing.html', app_name="KeyVault")

def get_all_records():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT h.id, u.username AS owner,
               h.hand_title, h.hand_url, h.hand_username, h.hand_password
        FROM hand_data h
        JOIN users u ON u.id = h.user_id
        ORDER BY h.id
    """)
    res = cur.fetchall()
    cur.close()
    conn.close()
    return res

@app.route("/delete/<int:record_id>", methods=["POST"])
def delete_record(record_id):
    if "user_id" not in session:
        return redirect(url_for("login"))
    delete_hand_record(record_id, session["user_id"])
    return redirect(url_for("hand_records"))

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        u = request.form["username"]
        p = request.form["password"]

        user = check_login(u, p)

        if user:
            session["user_id"] = user[0]
            session["username"] = u
            return redirect(url_for("hand_records"))
        else:
            return render_template("login.html", error="Invalid username or password")

    return render_template("login.html")

@app.route("/dashboard")
def hand_records():
    if "user_id" not in session:
        return redirect(url_for("login"))

    username = session.get("username")
    admin_mode = username in ADMIN_USERS

    if admin_mode:
        myrec = get_all_records()
        shared = []
    else:
        myrec = get_user_pms(session["user_id"])
        shared = get_shared_records_for_user(session["user_id"])

    return render_template(
        "dashboard.html",
        myrecords=myrec,
        shared=shared,
        admin_mode=admin_mode
    )

@app.route("/add",methods=["GET","POST"])
def add_record():
    if "user_id" not in session:
        return redirect(url_for("login"))
    if request.method=="POST":
        insert_hand_record(session["user_id"],request.form["hand_title"],request.form["hand_url"],
                        request.form["hand_username"],request.form["hand_password"])
        return redirect(url_for("hand_records"))
    return render_template("add.html")

@app.route("/edit/<int:record_id>", methods=["GET", "POST"])
def edit_record(record_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    rec = get_hand_record(record_id)
    if not rec:
        return "Not found", 404

    username = session.get("username")
    if rec[1] != session["user_id"] and username not in ADMIN_USERS:
        access = get_share_access(record_id, session["user_id"])
        if access != "readwrite":
            return "No permission", 403

    if request.method == "POST":
        update_hand_record(
            record_id,
            request.form["hand_title"],
            request.form["hand_url"],
            request.form["hand_username"],
            request.form["hand_password"]
        )
        rec = get_hand_record(record_id)
        shared_users = get_shared_users_for_record(record_id)
        return render_template("edit.html", record=rec, shared_users=shared_users, success="Changes have been saved successfully.")

    shared_users = get_shared_users_for_record(record_id)
    return render_template("edit.html", record=rec, shared_users=shared_users)

@app.route("/unshare/<int:record_id>/<int:target_user_id>", methods=["POST"])
def unshare_record(record_id, target_user_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    rec = get_hand_record(record_id)
    if not rec:
        return "Record not found", 404

    username = session.get("username")
    if rec[1] != session["user_id"] and username not in ADMIN_USERS:
        return "No permission to unshare", 403

    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        DELETE FROM hand_shares
        WHERE hand_id = %s AND shared_with_id = %s
    """, (record_id, target_user_id))
    conn.commit()
    cur.close()
    conn.close()

    return redirect(url_for("share_record", record_id=record_id))

@app.route("/delete_selected", methods=["POST"])
def delete_selected_records():
    if "user_id" not in session:
        return redirect(url_for("login"))

    ids_str_list = request.form.getlist("record_ids")
    if not ids_str_list:
        return redirect(url_for("hand_records"))

    ids = [int(i) for i in ids_str_list]
    username = session.get("username")

    conn = get_db_connection()
    cur = conn.cursor()
    if username in ADMIN_USERS:
        cur.execute("DELETE FROM hand_data WHERE id = ANY(%s)", (ids,))
    else:
        cur.execute("DELETE FROM hand_data WHERE id = ANY(%s) AND user_id = %s", (ids, session["user_id"]))
    conn.commit()
    cur.close()
    conn.close()

    return redirect(url_for("hand_records"))

@app.route("/search_users")
def search_users():
    if "user_id" not in session:
        return redirect(url_for("login"))

    q = request.args.get("q", "").strip()
    results = []

    if q:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT id, username
            FROM users
            WHERE username ILIKE %s
              AND id != %s
            LIMIT 10
        """, (f"%{q}%", session["user_id"]))
        
        rows = cur.fetchall()
        cur.close()
        conn.close()

        results = [{"id": row[0], "username": row[1]} for row in rows]

    return jsonify(results)

@app.route("/bulk_action", methods=["POST"])
def bulk_action():
    if "user_id" not in session:
        return redirect(url_for("login"))

    ids = [int(rid) for rid in request.form.getlist("record_ids")]
    action = request.form.get("action")
    username = session.get("username")

    conn = get_db_connection()
    cur = conn.cursor()
    success_msg = None

    if action == "delete":
        if ids:
            if username in ADMIN_USERS:
                cur.execute("DELETE FROM hand_data WHERE id = ANY(%s)", (ids,))
            else:
                cur.execute("DELETE FROM hand_data WHERE id = ANY(%s) AND user_id = %s", (ids, session["user_id"]))
            conn.commit()
            success_msg = "Selected records have been deleted successfully."

    elif action == "quickshare":
        user_ids = [int(uid) for uid in request.form.getlist("quickshare_username[]")]
        access_level = request.form.get("quickshare_access")
        if ids and user_ids and access_level:
            for rid in ids:
                rec = get_hand_record(rid)
                if not rec:
                    continue
                owner_id = rec[1]
                if owner_id != session["user_id"] and username not in ADMIN_USERS:
                    continue
                for cur_uid in user_ids:
                    if cur_uid == owner_id:
                        continue
                    cur.execute("""
                        SELECT id FROM hand_shares
                        WHERE hand_id=%s AND owner_id=%s AND shared_with_id=%s
                    """, (rid, owner_id, cur_uid))
                    existing = cur.fetchone()
                    if existing:
                        cur.execute("""
                            UPDATE hand_shares
                            SET access_level=%s
                            WHERE id=%s
                        """, (access_level, existing[0]))
                    else:
                        cur.execute("""
                            INSERT INTO hand_shares (hand_id, owner_id, shared_with_id, access_level)
                            VALUES (%s, %s, %s, %s)
                        """, (rid, owner_id, cur_uid, access_level))
            conn.commit()
            success_msg = "Selected records have been shared successfully."

    elif action == "unshare":
        user_ids = [int(uid) for uid in request.form.getlist("quickshare_username[]")]
        if ids and user_ids:
            for rid in ids:
                rec = get_hand_record(rid)
                if not rec:
                    continue
                owner_id = rec[1]
                if owner_id != session["user_id"] and username not in ADMIN_USERS:
                    continue
                for target_id in user_ids:
                    cur.execute("""
                        DELETE FROM hand_shares
                        WHERE hand_id = %s
                          AND shared_with_id = %s
                          AND owner_id = %s
                    """, (rid, target_id, owner_id))
            conn.commit()
            success_msg = "Selected records have been unshared successfully."

    cur.close()
    conn.close()
    params = urlencode({"success": success_msg}) if success_msg else ""
    return redirect(f"/dashboard?{params}")

@app.route("/change_access/<int:record_id>/<int:target_user_id>/<string:new_access>", methods=["POST"])
def change_access(record_id, target_user_id, new_access):
    if "user_id" not in session:
        return redirect(url_for("login"))

    rec = get_hand_record(record_id)
    if not rec:
        return "Record not found", 404

    username = session.get("username")
    if rec[1] != session["user_id"] and username not in ADMIN_USERS:
        return "No permission to change access", 403

    if new_access not in ["read", "readwrite"]:
        return "Invalid access level", 400

    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        UPDATE hand_shares
        SET access_level = %s
        WHERE hand_id = %s AND shared_with_id = %s
    """, (new_access, record_id, target_user_id))
    conn.commit()
    cur.close()
    conn.close()

    return redirect(url_for("share_record", record_id=record_id))

@app.route("/share/<int:record_id>", methods=["GET", "POST"])
def share_record(record_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    rec = get_hand_record(record_id)
    if not rec:
        return "Record not found", 404

    username = session.get("username")
    if rec[1] != session["user_id"] and username not in ADMIN_USERS:
        return "No permission to share", 403

    if request.method == "POST":
        usernames = request.form.getlist("share_user[]")
        access_level = request.form.get("access_level")
        if not usernames or not access_level:
            return "Username(s) and access level are required", 400

        conn = get_db_connection()
        cur = conn.cursor()
        owner_id = rec[1]
        if username in ADMIN_USERS:
            owner_id = session["user_id"]

        for uname in usernames:
            cur.execute("SELECT id FROM users WHERE username = %s", (uname,))
            target = cur.fetchone()
            if target:
                target_id = target[0]
                if target_id == owner_id:
                    continue
                cur.execute("""
                    SELECT id FROM hand_shares
                    WHERE hand_id=%s AND owner_id=%s AND shared_with_id=%s
                """, (record_id, owner_id, target_id))
                existing = cur.fetchone()
                if existing:
                    cur.execute("""
                        UPDATE hand_shares
                        SET access_level=%s
                        WHERE id=%s
                    """, (access_level, existing[0]))
                else:
                    cur.execute("""
                        INSERT INTO hand_shares (hand_id, owner_id, shared_with_id, access_level)
                        VALUES (%s, %s, %s, %s)
                    """, (record_id, owner_id, target_id, access_level))

        conn.commit()
        cur.close()
        conn.close()
        return redirect(url_for("share_record", record_id=record_id))

    shared_users = get_shared_users_for_record(record_id)
    return render_template("share.html", record=rec, shared_users=shared_users)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/about")
def about():
    return render_template("about.html")

if __name__ == "__main__":
    if AUTH_MODE.upper() == "AD":
        threading.Thread(target=run_sync_task, daemon=True).start()
        print("AD sync thread started (mode=AD).")
    else:
        print("Skipping AD sync (mode=LOCAL).")

    print(f"Starting KeyVault on {APP_HOST}:{APP_PORT} (debug={APP_DEBUG})")
    app.run(host=APP_HOST, port=APP_PORT, debug=APP_DEBUG)
