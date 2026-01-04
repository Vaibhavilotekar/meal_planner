# modules/planner_logic.py

import os
import random
import pandas as pd
import mysql.connector
from mysql.connector import Error
from dotenv import load_dotenv

# Load environment variables
dotenv_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'config', 'config.env')
load_dotenv(dotenv_path)

DB_HOST = os.getenv("DB_HOST")
DB_PORT = int(os.getenv("DB_PORT", 3306))
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_NAME = os.getenv("DB_NAME")

def get_db_connection():
    try:
        return mysql.connector.connect(
            host=DB_HOST,
            port=DB_PORT,
            user=DB_USER,
            password=DB_PASSWORD,
            database=DB_NAME
        )
    except Error as e:
        print("Database connection error:", e)
        return None


def fetch_recipes_df():
    conn = get_db_connection()
    if conn is None:
        return pd.DataFrame()

    try:
        df = pd.read_sql("SELECT * FROM recipes", conn)
        return df
    finally:
        conn.close()


def simple_generate_day_plan(target_calories=2000, diet_filter=None, max_cook_time=None):
    """
    Generates a simple daily meal plan (breakfast, lunch, dinner)
    """

    df = fetch_recipes_df()
    if df.empty:
        return {"error": "No recipes found"}

    # Apply diet filter
    if diet_filter:
        df = df[df["diet_type"].str.contains(diet_filter, case=False, na=False)]

    # Apply cook time filter
    if max_cook_time:
        df["cook_time"] = pd.to_numeric(df["cook_time"], errors="coerce").fillna(999)
        df = df[df["cook_time"] <= int(max_cook_time)]

    if df.empty:
        return {"error": "No recipes match your criteria"}

    # Ensure numeric
    for col in ["calories", "protein", "carbs", "fats"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    recipes = df.to_dict("records")

    if len(recipes) < 3:
        return {"error": "Not enough recipes to generate a plan"}

    best_plan = None
    best_diff = float("inf")

    for _ in range(1000):
        selected = random.sample(recipes, 3)
        total_cal = sum(int(r["calories"]) for r in selected)
        diff = abs(target_calories - total_cal)

        if diff < best_diff:
            best_diff = diff
            best_plan = selected

    return {
        "breakfast": best_plan[0],
        "lunch": best_plan[1],
        "dinner": best_plan[2],
        "total_calories": sum(int(r["calories"]) for r in best_plan)
    }
def generate_weekly_plan(
    target_calories=2000,
    diet_filter=None,
    max_cook_time_per_day=None
):
    """
    Generates a 7-day meal plan.
    """
    weekly_plan = {}
    weekly_calories = {}

    for day in range(1, 8):
        day_plan = simple_generate_day_plan(
            target_calories=target_calories,
            diet_filter=diet_filter,
            max_cook_time=max_cook_time_per_day
        )

        if "error" in day_plan:
            return {"error": "Unable to generate full weekly plan with given constraints"}

        weekly_plan[f"Day {day}"] = day_plan
        weekly_calories[f"Day {day}"] = day_plan["total_calories"]

    return {
        "weekly_plan": weekly_plan,
        "weekly_calories": weekly_calories
    }
