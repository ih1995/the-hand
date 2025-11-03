# 🖐️ The Hand Project

**The Hand Project** is a secure credential and record management platform written in **Python (Flask + PostgreSQL)**.  
It supports **dual authentication modes** (Active Directory or Local Database) and includes user‑friendly utilities to manage users and records.

---

## 🚀 Features

- 🔐 **Dual Authentication Mode**
  - `AD` — Authenticate via Active Directory (using `ldap3`)
  - `LOCAL` — Authenticate via local user database
- 👥 Role‑aware dashboard supporting:
  - Admin view (see all records + owners)
  - Standard user view (personal & shared records)
- 🔄 **Auto AD synchronization** (every 30 s when `AUTH_MODE="AD"`)
- 📄 CRUD for all hand records (`Title`, `URL`, `Username`, `Password`)
- 🤝 Record sharing with access levels (`read` / `readwrite`)
- 🧰 Local user admin utilities (`add_user.py`, `list_users.py`, `delete_user.py`)
- 🧼 Graceful exit handling for CLI tools (`Ctrl+C` safe)
- ⚙️ Centralized configuration via `config.py`
- 🪶 Lightweight, portable deployment (no external queue or web server required)

---

## 📁 Project Structure

```
the-hand/
│
├── the-hand.py             # Main Flask application
├── config.py               # Global configuration file
├── templates/              # HTML templates (dashboard, login, etc.)
├── static/                 # Static assets (CSS, JS, images)
│
├── sync_ad_users.py        # Syncs Active Directory users into local DB
│
├── add_user.py             # Adds local user accounts (plain password)
├── list_users.py           # Lists existing local users
├── delete_user.py          # Deletes specific or all local users
│
└── preper_db.sh            # Database schema initialization helper
```

---

## ⚙️ Configuration (`config.py`)

Below are the required variables in your `config.py` file:

```python
# --------------------------------------------------------------------------------- #
# Database variables
DB_HOST = "localhost"
DB_NAME = "the_hand"
DB_USER = "postgres"
DB_PASS = "123456"

# --------------------------------------------------------------------------------- #
# Active Directory variables
AD_SERVER = "1.2.3.4"
AD_PORT = 636
AD_DOMAIN = "homayouni.info"
AD_USERNAME = "Administrator"
AD_PASSWORD = "123456"
BASE_DN = "OU=the-hand,DC=homayoun,DC=info"
AD_FILTER = "(objectClass=user)"

# --------------------------------------------------------------------------------- #
# the-hand variables
APP_SECRET_KEY = "mysecretkey"
ADMIN_USERS = ["admin"]
APP_HOST = "127.0.0.1"
APP_PORT = "8080"
APP_DEBUG = True

# --------------------------------------------------------------------------------- #
# set 'AD' to use active directory authentication method
# set 'LOCAL' to use local postgres database as an authenticatio method
AUTH_MODE = "LOCAL"
```

---

## 🧩 Installation

### 1️⃣ Prerequisites

- Linux Ubuntu 20.04 / 22.04 / 24.04 LTS  
- Python 3.10+  
- PostgreSQL
- `apt-get install python3-psycopg2 ...` the dependencies [Use preper.sh]

### 2️⃣ Create Database

```bash
sudo -u postgres psql
CREATE DATABASE the_hand;
\q
```

If you have a setup script like `preper_db.sh`, simply run:
```bash
bash preper_db.sh
```

### 3️⃣ Install Python Dependencies

```bash
apt-get install -y python3-psycopg2 python3-sql python3-flask python3-ldap3 python3-psycopg2
```

> If `gunicorn` will be used for production:
```bash
pip install gunicorn
```

---

## 🧠 Running the Application

### 🔹 Development Mode

```bash
python3 the-hand.py
```

The app will start at:  
`http://localhost:8080` (or configured via `APP_HOST` / `APP_PORT`)

### 🔹 Production (Systemd)

Create a service file `/etc/systemd/system/the-hand.service`:

```ini
[Unit]
Description=The Hand Project
After=network.target postgresql.service

[Service]
WorkingDirectory=/opt/the-hand
ExecStart=/usr/bin/python3 /opt/the-hand/the-hand.py
Restart=always
RestartSec=5
TimeoutStartSec=10
User=root
Group=root
Environment="PYTHONUNBUFFERED=1"
Environment="FLASK_ENV=production"
Environment="APP_CONFIG=/opt/the-hand/config.py"
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
```

Then enable and run:

```bash
sudo systemctl daemon-reload
sudo systemctl enable the-hand.service
sudo systemctl start the-hand.service
```

Check status and logs:
```bash
sudo systemctl status the-hand.service
journalctl -u the-hand.service -f
```

---

## 🔧 Utility Scripts

`the-hand.py` manages the web application (authentication, record CRUD, sharing).  
The following utilities are for local user management:

---

### 🧩 `add_user.py`

Create a new **local** user interactively.

```bash
python3 add_user.py
```

**Features:**
- Prompts for username, password and confirmation.
- Password stored **as plaintext** (for LOCAL mode only).
- Safe exit on `Ctrl+C`.

---

### 📋 `list_users.py`

List all existing users and their passwords.

```bash
python3 list_users.py
```

**Output Example:**
```
=== Local Users List ===
👤 testuser
   🔑 mypassword
```

---

### ❌ `delete_user.py`

Delete a single user or all users interactively.

```bash
python3 delete_user.py
```

**Options:**
1. Delete all users  
2. Delete by username  

All prompts are text‑based and support clean exits using `Ctrl+C`.

---

### 🔄 `sync_ad_users.py`

Used **only** when `AUTH_MODE = "AD"`.  
Automatically imports and updates users from Active Directory every 30 seconds.

Can also be run manually:

```bash
python3 sync_ad_users.py
```

**Behavior:**
- Connects securely (LDAPS) to the configured AD server.
- Retrieves all `user` objects.
- Inserts non‑existing users into the local `users` table with a random 16‑character password.
- Skips execution automatically if `AUTH_MODE` is not "AD".

---

## 🖥️ Authentication Flow

| Mode | Description | Source |
|------|--------------|--------|
| LOCAL | Username/password checked in local Postgres table | `users` table |
| AD | Username/password checked against AD server | LDAP bind |

If AD mode is enabled, a background sync thread keeps user data up‑to‑date.

---

## 🧱 Database Schema (Simplified)

| Table | Purpose | Key Fields |
|--------|----------|------------|
| `users` | User credentials | `id`, `username`, `password` |
| `hand_data` | Stored password/record items | `id`, `user_id`, `hand_title`, `hand_url`, `hand_username`, `hand_password` |
| `hand_shares` | Sharing relationships | `hand_id`, `owner_id`, `shared_with_id`, `access_level` |

---

## 🧠 Developer Notes

- To switch between **AD** and **LOCAL** modes, simply edit:
  ```python
  AUTH_MODE = "AD"  # or "LOCAL"
  ```
- AD synchronization thread starts **only** if mode = "AD".
- All CLI utilities are safe to interrupt (`Ctrl+C` will exit gracefully).
- Dashboard templates adapt automatically to admin/non‑admin users.
- Plaintext passwords are used intentionally for local setups (security‑isolated).

---

## 🧾 License

The Hand Project is licensed under the GNU General Public License v3.0 (GPL‑3.0).

You are free to use, modify, and distribute this software, provided that:
- All redistributions must include the same license and attribution.
- Any derivative work must be released under GPL‑3.0 as well.
- There is no warranty; this software is provided “as is”.

For full license terms, see: [https://www.gnu.org/licenses/gpl-3.0.txt](https://www.gnu.org/licenses/gpl-3.0.txt)

---

## 💡 Author Notes
This script is part of the **Homayouni.info Infrastructure Toolkit**, a collection of deployment and observability automation utilities designed for reliability and minimal user intervention.

---

## Credits
- **Developed and maintained** – *Iman Homayouni*  
- **Documentation** – *ChatGPT (OpenAI)*  
© 2025 Homayouni.info