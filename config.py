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
