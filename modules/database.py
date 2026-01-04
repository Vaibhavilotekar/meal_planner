# modules/database.py
import mysql.connector
from mysql.connector import Error
import os
from dotenv import load_dotenv

# Explicit path to config.env (relative to this file)
dotenv_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'config', 'config.env')

print("DEBUG: expected dotenv path ->", dotenv_path)
print("DEBUG: file exists?", os.path.isfile(dotenv_path))

# If file exists, print first lines for verification
if os.path.isfile(dotenv_path):
    try:
        with open(dotenv_path, 'r', encoding='utf-8') as f:
            print("---- start of config.env ----")
            for i, line in enumerate(f):
                if i >= 50:
                    print("... (truncated)")
                    break
                print(line.rstrip())
            print("---- end of config.env ----")
    except Exception as e:
        print("Could not read config.env:", e)
else:
    print("config.env not found at expected location. Please ensure config\\config.env exists.")

# Load the dotenv explicitly
load_dotenv(dotenv_path)

# Print loaded environment values
print("DEBUG: loaded env values:")
for var in ("DB_HOST","DB_PORT","DB_USER","DB_PASSWORD","DB_NAME"):
    print(f"  {var} = {repr(os.getenv(var))}")

# Safely parse port
port_str = os.getenv("DB_PORT")
try:
    port = int(port_str) if port_str not in (None, "") else None
except ValueError:
    print("ERROR: DB_PORT is not a valid integer:", repr(port_str))
    port = None

def get_connection():
    host = os.getenv("DB_HOST") or "127.0.0.1"
    user = os.getenv("DB_USER") or "root"
    password = os.getenv("DB_PASSWORD") or  "StrongPwd123" 
    database = os.getenv("DB_NAME") or "meal_user"

    try:
        conn_args = dict(host=host, user=user, password=password, database=database)
        if port is not None:
            conn_args['port'] = port

        print("DEBUG: attempting mysql.connector.connect with:", conn_args)
        connection = mysql.connector.connect(**conn_args)

        if connection.is_connected():
            print("Connected to MySQL successfully!")
            return connection

    except Error as e:
        print("Database connection failed:", e)
        return None

if __name__ == "__main__":
    conn = get_connection()
    if conn:
        print("MySQL Connection Successful!")
        conn.close()
    else:
        print("Connection Failed")
