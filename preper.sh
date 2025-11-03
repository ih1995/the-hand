#!/bin/bash
# Programming and idea by : Iman Homayouni
# GitLab : https://gitlab.homayouni.info/
# Email : iman@homayouni.info
# Last update : Mon, 20 Oct 2025 13:59:33
# the-hand v1.0.0 [main branch]
# -------------------------------------------------------------------------------------------------------------------------------------- #
# Just run in focal|jammy|noble distribution [Linux Ubuntu 20.04|22.04|24.04]
# -------------------------------------------------------------------------------------------------------------------------------------- #

# read variables from config.py
read DB_HOST DB_NAME DB_USER DB_PASS <<< $(python3 -c "
from config import DB_HOST, DB_NAME, DB_USER, DB_PASS
print(DB_HOST, DB_NAME, DB_USER, DB_PASS)
")

# change directory to temp
cd /tmp/

# download check-root-privilege project
git -c http.sslVerify=false clone https://gitlab.homayouni.info/homayouni/check-root-privilege -b main

# run check-root-privilege script
bash /tmp/check-root-privilege/check-root-privilege.sh &> /dev/null
[ "$?" != "0" ] && echo 'Permission denied. use root user' && exit 1

# download find-os-version project
git -c http.sslVerify=false clone https://gitlab.homayouni.info/homayouni/find-os-version -b main

# run find-os-version script
bash /tmp/find-os-version/find-os-version.sh | grep -i 'focal\|jammy\|noble' &> /dev/null
[ "$?" != "0" ] && echo 'Only focal|jammy|noble distribution [Linux Ubuntu 20.04|22.04|24.04] supported' && exit 1

# update package headders
apt-get update

# install some packages
apt-get install -y python3-psycopg2 python3-sql python3-flask python3-ldap3 python3-psycopg2
apt-get install -y postgresql postgresql-contrib

# print msg on terminal
echo -e  "[>] This script remove the_hand database"
echo -en "[>] Press enter to continue " ; read null

sudo -u postgres psql -c "ALTER USER postgres WITH PASSWORD '${DB_PASS}';"

# generate random password for admin user
ADMIN_PASS=$(openssl rand -base64 12)

# connected to db to create some tables
export PGPASSWORD="$DB_PASS"
psql -h "$DB_HOST" -U "$DB_USER" <<EOF

DROP DATABASE the_hand;
CREATE DATABASE the_hand;
\connect the_hand;

CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    username TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS hand_data (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    second_owner_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    hand_title TEXT NOT NULL,
    hand_url TEXT NOT NULL,
    hand_username TEXT NOT NULL,
    hand_password TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS hand_shares (
    id SERIAL PRIMARY KEY,
    hand_id INTEGER NOT NULL REFERENCES hand_data(id) ON DELETE CASCADE,
    owner_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    shared_with_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    access_level TEXT NOT NULL CHECK (access_level IN ('read', 'readwrite'))
);

INSERT INTO users (username, password)
SELECT 'admin', '$ADMIN_PASS'
WHERE NOT EXISTS (SELECT 1 FROM users WHERE username='admin');

EOF

# print msg on terminal
echo -e "[>] Database and tables created/updated successfully with admin user and dual ownership column."
