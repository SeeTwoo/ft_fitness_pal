import dearpygui.dearpygui as dpg
import sqlite3

# --- DATABASE LOGIC ---
DB_NAME = "macros.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS settings (
                    id INTEGER PRIMARY KEY,
                    sex TEXT, age INTEGER, height REAL, weight REAL, 
                    neat REAL, surplus REAL)''')
    # Create a default profile if none exists
    c.execute("SELECT COUNT(*) FROM settings")
    if c.fetchone()[0] == 0:
        c.execute("INSERT INTO settings VALUES (1, 'Male', 30, 175, 80, 1.2, 0)")
    conn.commit()
    conn.close()

def load_settings_from_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT sex, age, height, weight, neat, surplus FROM settings WHERE id = 1")
    row = c.fetchone()
    conn.close()
    return row

def save_settings_to_db(sex, age, height, weight, neat, surplus):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('''UPDATE settings SET 
                 sex=?, age=?, height=?, weight=?, neat=?, surplus=? 
                 WHERE id = 1''', (sex, age, height, weight, neat, surplus))
    conn.commit()
    conn.close()

# --- APP STATE & CALCULATION ---
app_state = {
    "targets": {"cal": 2000, "pro": 150, "cho": 200, "fat": 70},
    "eaten": {"cal": 0, "pro": 0, "cho": 0, "fat": 0}
}

def recalculate_targets():
    # Load raw stats from DB
    sex, age, height, weight, neat, surplus_pct = load_settings_from_db()
    
    # 1. BMR (Mifflin-St Jeor)
    offset = 5 if sex == "Male" else -161
    bmr = (10 * weight) + (6.25 * height) - (5 * age) + offset
    
    # 2. TDEE (BMR * NEAT/Activity)
    tdee = bmr * neat
    
    # 3. Final Goal (TDEE + Surplus/Deficit %)
    # surplus_pct is e.g. 10 for 10% bulk, -20 for 20% cut
    target_cal = tdee * (1 + (surplus_pct / 100))
    
    # 4. Split (Standard 30% P, 40% C, 30% F)
    app_state["targets"] = {
        "cal": target_cal,
        "pro": (target_cal * 0.30) / 4,
        "cho": (target_cal * 0.40) / 4,
        "fat": (target_cal * 0.30) / 9
    }

# --- UI CALLBACKS ---

def refresh_dashboard_ui():
    recalculate_targets()
    targets = app_state["targets"]
    eaten = app_state["eaten"]
    
    # Update bars
    dpg.set_value("pb_cal", eaten["cal"] / targets["cal"])
    dpg.set_value("pb_pro", eaten["pro"] / targets["pro"])
    dpg.set_value("pb_cho", eaten["cho"] / targets["cho"])
    dpg.set_value("pb_fat", eaten["fat"] / targets["fat"])
    
    # Update labels
    dpg.set_value("lbl_cal", f"Calories: {int(eaten['cal'])} / {int(targets['cal'])} kcal")
    dpg.set_value("lbl_pro", f"Protein: {int(eaten['pro'])}g / {int(targets['pro'])}g")
    dpg.set_value("lbl_cho", f"Carbs: {int(eaten['cho'])}g / {int(targets['cho'])}g")
    dpg.set_value("lbl_fat", f"Fat: {int(eaten['fat'])}g / {int(targets['fat'])}g")

def on_save_settings():
    save_settings_to_db(
        dpg.get_value("set_sex"),
        dpg.get_value("set_age"),
        dpg.get_value("set_height"),
        dpg.get_value("set_weight"),
        dpg.get_value("set_neat"),
        dpg.get_value("set_surplus")
    )
    refresh_dashboard_ui()
    dpg.configure_item("settings_window", show=False)

def on_discard_settings():
    # Reload original values into the inputs
    sex, age, height, weight, neat, surplus = load_settings_from_db()
    dpg.set_value("set_sex", sex)
    dpg.set_value("set_age", age)
    dpg.set_value("set_height", height)
    dpg.set_value("set_weight", weight)
    dpg.set_value("set_neat", neat)
    dpg.set_value("set_surplus", surplus)
    dpg.configure_item("settings_window", show=False)

# --- UI LAYOUT ---
init_db()
dpg.create_context()

# (Optional) Font Loading code here...

with dpg.window(label="Macro Dashboard", tag="main_window"):
    dpg.add_text("Daily Progress", color=[100, 150, 255])
    dpg.add_text("Calories: --", tag="lbl_cal")
    dpg.add_progress_bar(tag="pb_cal", width=-1, height=30)
    
    with dpg.group(horizontal=True):
        with dpg.group(width=200):
            dpg.add_text("Protein", tag="lbl_pro")
            dpg.add_progress_bar(tag="pb_pro")
            dpg.add_text("Carbs", tag="lbl_cho")
            dpg.add_progress_bar(tag="pb_cho")
            dpg.add_text("Fat", tag="lbl_fat")
            dpg.add_progress_bar(tag="pb_fat")

    dpg.add_spacer(height=20)
    with dpg.group(horizontal=True):
        dpg.add_button(label="EAT", width=100, height=40)
        dpg.add_button(label="ADD FOOD", width=100, height=40)
        dpg.add_button(label="SETTINGS", width=100, height=40, 
                       callback=lambda: dpg.configure_item("settings_window", show=True))

# SETTINGS WINDOW
current_sex, current_age, current_h, current_w, current_neat, current_surp = load_settings_from_db()

with dpg.window(label="User Settings", tag="settings_window", modal=True, show=False, width=350):
    dpg.add_combo(["Male", "Female"], label="Sex", tag="set_sex", default_value=current_sex)
    dpg.add_input_int(label="Age", tag="set_age", default_value=current_age)
    dpg.add_input_float(label="Size (cm)", tag="set_height", default_value=current_h)
    dpg.add_input_float(label="Weight (kg)", tag="set_weight", default_value=current_w)
    
    dpg.add_separator()
    dpg.add_text("Activity & Goal")
    dpg.add_combo([1.2, 1.375, 1.55, 1.725, 1.9], label="NEAT (Multiplier)", 
                  tag="set_neat", default_value=current_neat)
    dpg.add_input_float(label="Surplus/Deficit %", tag="set_surplus", default_value=current_surp)
    dpg.add_text("Tip: Use -20 for cut, 0 for maintenance, 10 for bulk", color=[150, 150, 150])

    dpg.add_spacer(height=10)
    with dpg.group(horizontal=True):
        dpg.add_button(label="SAVE", callback=on_save_settings, width=120)
        dpg.add_button(label="DISCARD", callback=on_discard_settings, width=120)

dpg.create_viewport(title='MacroTracker', width=500, height=600)
dpg.setup_dearpygui()
dpg.show_viewport()
dpg.set_primary_window("main_window", True)

# Initial refresh to show data on startup
refresh_dashboard_ui()

dpg.start_dearpygui()
dpg.destroy_context()
