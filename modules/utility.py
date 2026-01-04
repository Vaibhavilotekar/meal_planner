# modules/utility.py
import json

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
import os
from collections import Counter

def extract_grocery_list(plan):
    """
    Extract and normalize ingredients from meal plan.
    Each recipe has ingredients stored as 'item1;item2;item3'
    """
    ingredients = []

    for meal in ["breakfast", "lunch", "dinner"]:
        recipe = plan.get(meal)
        if recipe and recipe.get("ingredients"):
            items = recipe["ingredients"].split(";")
            ingredients.extend([i.strip().lower() for i in items])

    # Count duplicates
    grocery_counter = Counter(ingredients)
    return grocery_counter


def generate_grocery_pdf(grocery_counter, filename="grocery_list.pdf"):
    file_path = os.path.join("static", filename)

    c = canvas.Canvas(file_path, pagesize=A4)
    width, height = A4

    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, height - 50, "Grocery List")

    c.setFont("Helvetica", 12)
    y = height - 100

    for item, count in grocery_counter.items():
        text = f"- {item.title()}"
        if count > 1:
            text += f"  (x{count})"
        c.drawString(50, y, text)
        y -= 20
        if y < 50:
            c.showPage()
            y = height - 50

    c.save()
    return file_path


def extract_weekly_grocery_list(weekly_plan):
    """
    Extract ingredients from a full weekly plan (7 days).
    """
    ingredients = []

    for day_plan in weekly_plan.values():
        for meal in ["breakfast", "lunch", "dinner"]:
            recipe = day_plan.get(meal)
            if recipe and recipe.get("ingredients"):
                items = recipe["ingredients"].split(";")
                ingredients.extend([i.strip().lower() for i in items])

    return Counter(ingredients)

SUBSTITUTION_MAP = {
    "milk": ["almond milk", "soy milk"],
    "spinach": ["kale"],
    "paneer": ["tofu"],
    "chicken": ["soy chunks", "paneer"],
    "egg": ["tofu", "chickpea flour"]
}

def suggest_substitutions(grocery_counter):
    suggestions = {}
    for item in grocery_counter:
        if item in SUBSTITUTION_MAP:
            suggestions[item] = SUBSTITUTION_MAP[item]
    return suggestions

def estimate_cost(grocery_counter, price_file="data/prices.json"):
    if not os.path.isfile(price_file):
        return 0, {}

    with open(price_file, "r") as f:
        prices = json.load(f)

    total = 0
    breakdown = {}

    for item, count in grocery_counter.items():
        price = prices.get(item)
        if price:
            cost = price * count
            breakdown[item] = cost
            total += cost
        else:
            breakdown[item] = None  # unknown price

    return total, breakdown
