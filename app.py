from flask import Flask, render_template, request, jsonify, redirect, url_for, session, flash, send_file
import os
import mysql.connector
from dotenv import load_dotenv
from functools import wraps
from jinja2 import FileSystemLoader

from modules import chatbot
from modules import utility, recipe_data, planner_logic, auth

# --------------------------------------------------
# Load environment variables
# --------------------------------------------------
load_dotenv()

# --------------------------------------------------
# Flask App Setup
# --------------------------------------------------
app = Flask(__name__, template_folder="templates", static_folder="static")

app.jinja_loader = FileSystemLoader(
    searchpath="templates",
    encoding="utf-8"
)

app.secret_key = os.getenv("SECRET_KEY", "change_this_secret")

# --------------------------------------------------
# Decorators
# --------------------------------------------------
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("user"):
            flash("Please login to access this page.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("user"):
            flash("Please login first.", "warning")
            return redirect(url_for("login"))

        if session["user"].get("role") != "admin":
            flash("Admin access only.", "danger")
            return redirect(url_for("dashboard"))

        return f(*args, **kwargs)
    return decorated

# --------------------------------------------------
# Home
# --------------------------------------------------
@app.route("/")
def home():
    return render_template("dashboard.html")

# --------------------------------------------------
# Signup
# --------------------------------------------------
@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "GET":
        return render_template("signup.html")

    name = request.form.get("name")
    email = request.form.get("email")
    password = request.form.get("password")
    confirm = request.form.get("confirm_password")

    if not (name and email and password and confirm):
        flash("Please fill all required fields.", "danger")
        return redirect(url_for("signup"))

    if password != confirm:
        flash("Passwords do not match.", "danger")
        return redirect(url_for("signup"))

    success, err = auth.create_user(name=name, email=email, password=password)
    if not success:
        flash(f"Registration failed: {err}", "danger")
        return redirect(url_for("signup"))

    flash("Registration successful. Please login.", "success")
    return redirect(url_for("login"))

# --------------------------------------------------
# Login
# --------------------------------------------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html")

    email = request.form.get("email")
    password = request.form.get("password")

    if not (email and password):
        flash("Enter email and password.", "danger")
        return redirect(url_for("login"))

    user = auth.authenticate_user(email, password)

    if not user:
        flash("Invalid credentials.", "danger")
        return redirect(url_for("login"))

    session["user"] = {
        "id": user["id"],
        "name": user.get("name"),
        "email": user.get("email"),
        "role": user.get("role")
    }

    flash("Logged in successfully.", "success")

    if user.get("role") == "admin":
        return redirect(url_for("admin_dashboard"))

    return redirect(url_for("dashboard"))

# --------------------------------------------------
# Dashboard
# --------------------------------------------------
@app.route("/dashboard")
@login_required
def dashboard():

    return render_template("dashboard.html")


# --------------------------------------------------
# Chatbot
# --------------------------------------------------
@app.route("/chat", methods=["POST"])
@login_required
def chat():
    data = request.json
    user_message = data.get("message", "")
    reply = chatbot.get_bot_response(user_message)
    return jsonify({"reply": reply})

# --------------------------------------------------
# Logout
# --------------------------------------------------
@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out.", "info")
    return redirect(url_for("home"))

# --------------------------------------------------
# Recipes
# --------------------------------------------------
@app.route("/recipes")
@login_required
def recipes():
    csv_path = os.path.join(os.path.dirname(__file__), "data", "recipes.csv")
    recipes_list = []

    if os.path.isfile(csv_path):
        import pandas as pd
        df = pd.read_csv(csv_path)
        recipes_list = df.to_dict("records")
    else:
        try:
            df = planner_logic.fetch_recipes_df()
            recipes_list = df.to_dict("records")
        except Exception:
            recipes_list = []

    return render_template("recipes.html", recipes=recipes_list)



## diets info   

@app.route("/diets")
def diets():
    return render_template("diets.html")

# --------------------------------------------------
# Generate Daily Plan
@app.route("/generate_plan", methods=["GET", "POST"])
@login_required
def generate_plan():
    if request.method == "GET":
        return render_template("generate_plan.html")

    target = int(request.form.get("target_calories", 2000))
    diet = request.form.get("diet_type") or None
    max_time = request.form.get("max_cook_time") or None

    plan = planner_logic.simple_generate_day_plan(
        target_calories=target,
        diet_filter=diet,
        max_cook_time=max_time
    )

    # ✅ CREATE DB CONNECTION HERE
    conn = mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME")
    )
    cursor = conn.cursor()

    cursor.execute(
        "INSERT INTO meal_plans (user_id, plan_type) VALUES (%s, %s)",
        (session["user"]["id"], "daily")
    )

    conn.commit()
    cursor.close()
    conn.close()

    session["last_plan"] = plan
    return render_template("plan_result.html", plan=plan)




#####
#daily grocery 
######
@app.route("/grocery_list")
@login_required
def grocery_list():
    plan = session.get("last_plan")
    if not plan:
        flash("Generate a meal plan first.", "warning")
        return redirect(url_for("generate_plan"))

    grocery_counter = utility.extract_grocery_list(plan)

    print("Plan from session:", plan)  # Debug
    print("Grocery list extracted:", grocery_counter)  # Debug

    return render_template("grocery_list.html", groceries=grocery_counter)



@app.route("/rate_plan", methods=["POST"])
@login_required
def rate_plan():
    data = request.json
    rating = data.get("rating")
    plan_type = data.get("plan_type")  # daily / weekly
    user_id = session["user"]["id"]

    if plan_type not in ["daily", "weekly"] or not rating:
        return jsonify({"error": "Invalid data"}), 400

    conn = mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME")
    )
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO meal_plan_ratings (user_id, plan_type, rating)
        VALUES (%s, %s, %s)
        ON DUPLICATE KEY UPDATE rating = VALUES(rating)
    """, (user_id, plan_type, rating))

    conn.commit()
    cursor.close()
    conn.close()

    return jsonify({"success": True})


# --------------------------------------------------
# Weekly Plan
# --------------------------------------------------
@app.route("/weekly_plan", methods=["GET", "POST"])
@login_required
def weekly_plan():
    if request.method == "GET":
        return render_template("weekly_plan.html")

    target = int(request.form.get("target_calories", 2000))
    diet = request.form.get("diet_type") or None
    max_time = request.form.get("max_cook_time") or None

    result = planner_logic.generate_weekly_plan(
        target_calories=target,
        diet_filter=diet,
        max_cook_time_per_day=max_time
    )

    # ✅ INSERT WEEKLY PLAN
    conn = mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME")
    )
    cursor = conn.cursor()

    cursor.execute(
        "INSERT INTO meal_plans (user_id, plan_type) VALUES (%s, %s)",
        (session["user"]["id"], "weekly")
    )

    conn.commit()
    cursor.close()
    conn.close()

    session["weekly_plan"] = result["weekly_plan"]

    return render_template(
        "weekly_plan.html",
        weekly_plan=result["weekly_plan"],
        weekly_calories=result["weekly_calories"]
    )


# --------------------------------------------------
# Weekly Grocery
# --------------------------------------------------
@app.route("/weekly_grocery")
@login_required
def weekly_grocery():
    weekly_data = session.get("weekly_plan")
    if not weekly_data:
        flash("Generate a weekly plan first.", "warning")
        return redirect(url_for("weekly_plan"))

    groceries = utility.extract_weekly_grocery_list(weekly_data)
    return render_template("weekly_grocery.html", groceries=groceries)

# --------------------------------------------------
# Weekly Cost
# --------------------------------------------------
@app.route("/weekly_cost")
@login_required
def weekly_cost():
    weekly_data = session.get("weekly_plan")
    if not weekly_data:
        flash("Generate a weekly plan first.", "warning")
        return redirect(url_for("weekly_plan"))

    groceries = utility.extract_weekly_grocery_list(weekly_data)
    substitutions = utility.suggest_substitutions(groceries)
    total, breakdown = utility.estimate_cost(groceries)

    return render_template(
        "weekly_cost.html",
        groceries=groceries,
        substitutions=substitutions,
        total=total,
        breakdown=breakdown
    )

# --------------------------------------------------
# Download Grocery PDF
# --------------------------------------------------
@app.route("/download_grocery_pdf")
@login_required
def download_grocery_pdf():
    plan = session.get("last_plan")
    if not plan:
        flash("Generate a meal plan first.", "warning")
        return redirect(url_for("generate_plan"))

    groceries = utility.extract_grocery_list(plan)
    pdf_path = utility.generate_grocery_pdf(groceries)
    return send_file(pdf_path, as_attachment=True)

@app.route("/admin/dashboard")
@login_required
@admin_required
def admin_dashboard():
    conn = mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME")
    )
    cursor = conn.cursor(dictionary=True)

    # -----------------------------
    # TOTAL USERS
    # -----------------------------
    cursor.execute("SELECT COUNT(*) AS total_users FROM users")
    total_users = cursor.fetchone()["total_users"]

    # -----------------------------
    # TOTAL RECIPES
    # -----------------------------
    cursor.execute("SELECT COUNT(*) AS total_recipes FROM recipes")
    total_recipes = cursor.fetchone()["total_recipes"]

    # -----------------------------
    # TOTAL MEALS GENERATED ✅ FIX
    # -----------------------------
    cursor.execute("SELECT COUNT(*) AS total_meals FROM meal_plans")
    total_meals = cursor.fetchone()["total_meals"]

    # -----------------------------
    # AVERAGE DAILY RATING
    # -----------------------------
    cursor.execute("""
        SELECT ROUND(AVG(rating), 2) AS avg_daily
        FROM meal_plan_ratings
        WHERE plan_type = 'daily'
    """)
    row = cursor.fetchone()
    avg_daily = row["avg_daily"] if row and row["avg_daily"] else 0

    # -----------------------------
    # AVERAGE WEEKLY RATING
    # -----------------------------
    cursor.execute("""
        SELECT ROUND(AVG(rating), 2) AS avg_weekly
        FROM meal_plan_ratings
        WHERE plan_type = 'weekly'
    """)
    row = cursor.fetchone()
    avg_weekly = row["avg_weekly"] if row and row["avg_weekly"] else 0

    # -----------------------------
    # MEALS GENERATED PER USER (CHART)
    # -----------------------------
    cursor.execute("""
        SELECT u.name, COUNT(mp.id) AS meal_count
        FROM users u
        LEFT JOIN meal_plans mp ON u.id = mp.user_id
        GROUP BY u.id, u.name
    """)
    user_meals = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        "admin_dashboard.html",
        total_users=total_users,
        total_recipes=total_recipes,
        total_meals=total_meals,   # ✅ NOW DEFINED
        avg_daily=avg_daily,
        avg_weekly=avg_weekly,
        user_meals=user_meals
    )


# --------------------------------------------------
# ADMIN USERS
# --------------------------------------------------
@app.route("/admin/users")
@login_required
@admin_required
def admin_users():
    conn = mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME")
    )
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT id, name, email, role FROM users")
    users = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template("admin_users.html", users=users)

# --------------------------------------------------
# ADMIN RECIPES
# --------------------------------------------------
@app.route("/admin/recipes", methods=["GET", "POST"])
@login_required
@admin_required
def admin_recipes():
    conn = mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME")
    )
    cursor = conn.cursor(dictionary=True)
    youtube_url = request.form.get("youtube_url")

    cursor

    if request.method == "POST":
        cursor.execute("""
            INSERT INTO recipes (name, calories, diet_type, cook_time)
            VALUES (%s, %s, %s, %s)
        """, (
            request.form["name"],
            request.form["calories"],
            request.form["diet_type"],
            request.form["cook_time"]
        ))
        conn.commit()
        flash("Recipe added successfully.", "success")

    cursor.execute("SELECT * FROM recipes")
    recipes = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template("admin_recipes.html", recipes=recipes)

# --------------------------------------------------
# DELETE RECIPE
# --------------------------------------------------
@app.route("/admin/recipe/delete/<int:recipe_id>")
@login_required
@admin_required
def delete_recipe(recipe_id):
    conn = mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME")
    )
    cursor = conn.cursor()

    cursor.execute("DELETE FROM recipes WHERE id = %s", (recipe_id,))
    conn.commit()

    cursor.close()
    conn.close()

    flash("Recipe deleted.", "info")
    return redirect(url_for("admin_recipes"))







# --------------------------------------------------
# Run App
# --------------------------------------------------
if __name__ == "__main__":
    app.run(debug=True)
