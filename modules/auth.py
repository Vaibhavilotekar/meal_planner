# modules/auth.py
import os
import mysql.connector
from mysql.connector import Error
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv

dotenv_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'config', 'config.env')
load_dotenv(dotenv_path)

DB_HOST = os.getenv('DB_HOST', '127.0.0.1')
DB_PORT = int(os.getenv('DB_PORT', 3306))
DB_USER = os.getenv('DB_USER', 'meal_user')
DB_PASSWORD = os.getenv('DB_PASSWORD', 'StrongPwd123')
DB_NAME = os.getenv('DB_NAME', 'meal_planner')

def get_db_connection():
    try:
        conn = mysql.connector.connect(
            host=DB_HOST, port=DB_PORT, user=DB_USER, password=DB_PASSWORD, database=DB_NAME
        )
        return conn
    except Error as e:
        print("DB connection failed:", e)
        return None

def create_user(name, email, password, **kwargs):
    """Create a new user with hashed password. Returns True on success, False if email exists."""
    conn = get_db_connection()
    if conn is None:
        return False, "DB connection failed"
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM users WHERE email = %s", (email,))
        if cursor.fetchone():
            return False, "Email already registered"
        pwd_hash = generate_password_hash(password)
        sql = """INSERT INTO users (name, email, password, age, gender, diet_preference, allergies)
                 VALUES (%s,%s,%s,%s,%s,%s,%s)"""
        cursor.execute(sql, (
            name, email, pwd_hash,
            kwargs.get('age'),
            kwargs.get('gender'),
            kwargs.get('diet_preference'),
            kwargs.get('allergies')
        ))
        conn.commit()
        return True, None
    except Error as e:
        return False, str(e)
    finally:
        cursor.close()
        conn.close()

def authenticate_user(email, password):
    """Return user dict (without password) if credentials valid, else None."""
    conn = get_db_connection()
    if conn is None:
        return None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
        row = cursor.fetchone()
        if not row:
            return None
        stored_hash = row.get('password')
        if not stored_hash:
            return None
        if check_password_hash(stored_hash, password):
            # remove password before returning
            row.pop('password', None)
            return row
        return None
    except Error as e:
        print("Auth DB error:", e)
        return None
    finally:
        cursor.close()
        conn.close()
