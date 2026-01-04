# modules/recipe_data.py
import os
import csv 
import mysql.connector
from mysql.connector import Error
from dotenv import load_dotenv
import pandas as pd

# load env explicitly (path relative to modules/)
dotenv_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'config', 'config.env')
load_dotenv(dotenv_path)

DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_PORT = int(os.getenv("DB_PORT", 3306))
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_NAME = os.getenv("DB_NAME", "meal_planner")

CSV_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'recipes.csv')

def get_connection():
    try:
        conn = mysql.connector.connect(
            host=DB_HOST, port=DB_PORT, user=DB_USER, password=DB_PASSWORD, database=DB_NAME
        )
        return conn
    except Error as e:
        print("DB connection failed:", e)
        return None

def load_csv_to_dataframe(csv_path=CSV_PATH):
    if not os.path.isfile(csv_path):
        raise FileNotFoundError(f"CSV file not found: {csv_path}")
    # Use pandas for robust parsing
    df = pd.read_csv(csv_path)
    # Basic validation & normalization
    expected_cols = ['name','ingredients','calories','protein','carbs','fats','cook_time','diet_type']
    missing = [c for c in expected_cols if c not in df.columns]
    if missing:
        raise ValueError(f"CSV missing columns: {missing}")
    df = df[expected_cols].fillna("")  # replace NaNs with empty strings
    return df

def insert_recipes_from_df(df):
    conn = get_connection()
    if conn is None:
        print("Cannot connect to DB.")
        return
    try:
        cursor = conn.cursor()
        insert_sql = """
            INSERT INTO recipes (name, ingredients, calories, protein, carbs, fats, cook_time, diet_type)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """
        # Optional: you can clear table first (uncomment if desired)
        # cursor.execute("TRUNCATE TABLE recipes;")

        # Insert rows, avoid duplicates by checking name (simple approach)
        for idx, row in df.iterrows():
            name = str(row['name']).strip()
            ingredients = str(row['ingredients']).strip()
            calories = int(row['calories']) if str(row['calories']).strip() != "" else None
            protein = float(row['protein']) if str(row['protein']).strip() != "" else None
            carbs = float(row['carbs']) if str(row['carbs']).strip() != "" else None
            fats = float(row['fats']) if str(row['fats']).strip() != "" else None
            cook_time = int(row['cook_time']) if str(row['cook_time']).strip() != "" else None
            diet_type = str(row['diet_type']).strip()

            # Check if recipe with same name exists
            cursor.execute("SELECT id FROM recipes WHERE name = %s", (name,))
            if cursor.fetchone():
                print(f"Skipping existing recipe: {name}")
                continue

            cursor.execute(insert_sql, (name, ingredients, calories, protein, carbs, fats, cook_time, diet_type))
        conn.commit()
        print("CSV loaded into recipes table successfully.")
    except Error as e:
        print("Error inserting recipes:", e)
    finally:
        cursor.close()
        conn.close()

if __name__ == "__main__":
    try:
        df = load_csv_to_dataframe()
        print(f"Loaded {len(df)} rows from CSV.")
        insert_recipes_from_df(df)
    except Exception as ex:
        print("Failed:", ex)
