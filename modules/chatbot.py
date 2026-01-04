def get_bot_response(message, recipes=None):
    msg = message.lower()

    # ===== DIET EXPLANATIONS =====
    if "keto" in msg:
        return "Keto is a low-carb, high-fat diet that helps with weight loss and blood sugar control."

    if "vegan" in msg:
        return "Vegan diet excludes all animal products and focuses on plant-based nutrition."

    if "vegetarian" in msg:
        return "Vegetarian diet excludes meat but includes vegetables, fruits, grains, and dairy."

    if "paleo" in msg:
        return "Paleo diet focuses on whole foods like meat, fish, fruits, and vegetables."

    if "mediterranean" in msg:
        return "Mediterranean diet emphasizes olive oil, fish, fruits, vegetables, and whole grains."

    if "anything" in msg:
        return "Anything diet allows all food groups and focuses on balanced, mindful eating."

    # ===== MEAL SUGGESTIONS =====
    if "low calorie" in msg or "low-calorie" in msg:
        return "For low-calorie meals, prefer salads, soups, grilled vegetables, and lean protein."

    if "dinner" in msg:
        return "A healthy dinner option would be grilled protein with vegetables."

    if "breakfast" in msg:
        return "A healthy breakfast could include oats, fruits, and nuts."

    # ===== APP NAVIGATION HELP =====
    if "weekly plan" in msg:
        return "You can generate a weekly plan from the Weekly Plan section in the navbar."

    if "daily plan" in msg or "generate plan" in msg:
        return "Use the Daily Plan page to generate a personalized meal plan."

    if "recipes" in msg:
        return "You can view all recipes from the Recipes section in the navbar."

    # ===== PRICING / LIMIT =====
    if "free" in msg or "limit" in msg:
        return "Free users can generate up to 5 meal plans."

    if "upgrade" in msg or "premium" in msg:
        return "Premium features are planned for future versions of the app."

    # ===== FALLBACK =====
    return (
        "I can help with diets, meal plans, calories, grocery lists, and app navigation. "
        "Try asking about keto, vegan, weekly plan, or low-calorie meals."
    )
