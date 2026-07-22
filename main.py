import dearpygui.dearpygui as dpg
import sqlite3
import csv
import tkinter as tk
from tkinter import filedialog
from datetime import date

# --- DATABASE LOGIC ---
DB_NAME = "macros.db"

def export_to_csv():
    # Use tkinter for a native "Save As" dialog
    root = tk.Tk(); root.withdraw()
    path = filedialog.asksaveasfilename(defaultextension=".csv")
    root.destroy()
    
    if path:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute("SELECT name, calories, protein, carbs, fat, serving_weight FROM food_library")
        rows = cursor.fetchall()
        
        with open(path, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(["Name", "Calories", "Protein", "Carbs", "Fat", "ServingWeight"])
            writer.writerows(rows)
        conn.close()

def import_from_csv():
    root = tk.Tk(); root.withdraw()
    path = filedialog.askopenfilename(filetypes=[("CSV files", "*.csv")])
    root.destroy()
    
    if path:
        conn = sqlite3.connect(DB_NAME)
        with open(path, 'r') as f:
            reader = csv.DictReader(f)
            for row in reader:
                conn.execute('''INSERT INTO food_library (name, calories, protein, carbs, fat, serving_weight) 
                                VALUES (?, ?, ?, ?, ?, ?)''', 
                             (row['Name'], row['Calories'], row['Protein'], row['Carbs'], row['Fat'], row['ServingWeight']))
        conn.commit()
        conn.close()
        refresh_food_table()

def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS settings (
                    id INTEGER PRIMARY KEY,
                    sex TEXT, age INTEGER, height REAL, weight REAL, 
                    neat REAL, surplus REAL)''')
    # Create a default profile if none exists
    c.execute('''CREATE TABLE IF NOT EXISTS food_library (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT,
                calories REAL,
                protein REAL, 
                carbs REAL, 
                fat REAL,
                serving_weight REAL)''')
    c.execute('''CREATE TABLE IF NOT EXISTS daily_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT,
                food_id INTEGER,
                grams REAL)''')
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

def get_daily_eaten():
    today = date.today().isoformat()
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    # Join log with library to get macro data
    query = '''
        SELECT SUM((l.grams / 100.0) * f.calories),
               SUM((l.grams / 100.0) * f.protein),
               SUM((l.grams / 100.0) * f.carbs),
               SUM((l.grams / 100.0) * f.fat)
        FROM daily_log l
        JOIN food_library f ON l.food_id = f.id
        WHERE l.date = ?
    '''
    c.execute(query, (today,))
    res = c.fetchone()
    conn.close()
    
    # Update app state (handle None if nothing eaten yet)
    app_state["eaten"] = {
        "cal": res[0] or 0,
        "pro": res[1] or 0,
        "cho": res[2] or 0,
        "fat": res[3] or 0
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
    get_daily_eaten()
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

# To keep track of the full list for filtering
food_list_cache = [] 

def open_eat_window():
    global food_list_cache
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT id, name, serving_weight FROM food_library")
    food_list_cache = c.fetchall()
    conn.close()
    
    update_food_listbox("") # Initialize list
    dpg.configure_item("eat_window", show=True)

def update_food_listbox(filter_text):
    # Filter the cache based on user input
    filtered = [f"{f[1]} ({f[2]}g)" for f in food_list_cache if filter_text.lower() in f[1].lower()]
    dpg.configure_item("eat_food_selection", items=filtered)

def confirm_eat():
    selected_str = dpg.get_value("eat_food_selection")
    if not selected_str: return
    
    # Extract name from string "Name (XXg)"
    name_part = selected_str.rsplit(" (", 1)[0]
    food_data = next(f for f in food_list_cache if f[1] == name_part)
    food_id, _, serving_weight = food_data
    
    amount = dpg.get_value("eat_quantity")
    is_servings = dpg.get_value("eat_unit") == "Servings"
    
    final_grams = amount * serving_weight if is_servings else amount
    
    # Save to DB
    conn = sqlite3.connect(DB_NAME)
    conn.execute("INSERT INTO daily_log (date, food_id, grams) VALUES (?, ?, ?)",
                 (date.today().isoformat(), food_id, final_grams))
    conn.commit()
    conn.close()
    
    # Refresh everything
    refresh_dashboard_ui()
    dpg.configure_item("eat_window", show=False)

# --- UI LAYOUT ---
init_db()
dpg.create_context()

# --- THEMES ---
with dpg.theme() as green_button_theme:
    with dpg.theme_component(dpg.mvButton):
        dpg.add_theme_color(dpg.mvThemeCol_Button, [0, 100, 0])
        dpg.add_theme_color(dpg.mvThemeCol_ButtonHovered, [0, 130, 0])
        dpg.add_theme_color(dpg.mvThemeCol_ButtonActive, [0, 150, 0])

with dpg.theme() as red_button_theme:
    with dpg.theme_component(dpg.mvButton):
        dpg.add_theme_color(dpg.mvThemeCol_Button, [100, 0, 0])
        dpg.add_theme_color(dpg.mvThemeCol_ButtonHovered, [130, 0, 0])
        dpg.add_theme_color(dpg.mvThemeCol_ButtonActive, [150, 0, 0])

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
        dpg.add_button(label="EAT", width=100, height=40,
                       callback=open_eat_window)
        dpg.add_button(label="ADD FOOD", width=100, height=40,
                       callback=lambda: dpg.configure_item("food_manager_window", show=True))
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

selected_food_id = None

def refresh_food_table():
    dpg.delete_item("food_table_list", children_only=True)
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM food_library")
    for row in cursor.fetchall():
        with dpg.table_row(parent="food_table_list"):
            # When clicking a name, fill the editor
            dpg.add_selectable(label=row[1], callback=fill_editor, user_data=row)
            dpg.add_text(f"{row[2]}") # Cals
            dpg.add_text(f"{row[3]}/{row[4]}/{row[5]}") # P/C/F
            dpg.add_text(f"{row[6]}g") # Serving
    conn.close()

def fill_editor(sender, app_data, user_data):
    global selected_food_id
    selected_food_id = user_data[0]
    dpg.set_value("edit_name", user_data[1])
    dpg.set_value("edit_cal", user_data[2])
    dpg.set_value("edit_pro", user_data[3])
    dpg.set_value("edit_cho", user_data[4])
    dpg.set_value("edit_fat", user_data[5])
    dpg.set_value("edit_serv", user_data[6])

def save_food():
    global selected_food_id
    vals = (dpg.get_value("edit_name"), dpg.get_value("edit_cal"), dpg.get_value("edit_pro"),
            dpg.get_value("edit_cho"), dpg.get_value("edit_fat"), dpg.get_value("edit_serv"))
    
    conn = sqlite3.connect(DB_NAME)
    if selected_food_id: # Update
        conn.execute("UPDATE food_library SET name=?, calories=?, protein=?, carbs=?, fat=?, serving_weight=? WHERE id=?", (*vals, selected_food_id))
    else: # Insert
        conn.execute("INSERT INTO food_library (name, calories, protein, carbs, fat, serving_weight) VALUES (?,?,?,?,?,?)", vals)
    conn.commit()
    conn.close()
    refresh_food_table()
    clear_editor()

def delete_food():
    if selected_food_id:
        conn = sqlite3.connect(DB_NAME)
        conn.execute("DELETE FROM food_library WHERE id=?", (selected_food_id,))
        conn.commit()
        conn.close()
        refresh_food_table()
        clear_editor()

def clear_editor():
    global selected_food_id
    selected_food_id = None
    for tag in ["edit_name", "edit_cal", "edit_pro", "edit_cho", "edit_fat", "edit_serv"]:
        dpg.set_value(tag, "" if "name" in tag else 0.0)

# --- UI WINDOW ---
with dpg.window(label="Food Library Manager", tag="food_manager_window", show=False, width=700, height=500):
    with dpg.group(horizontal=True):
        # LEFT SIDE: The List
        with dpg.child_window(width=400):
            dpg.add_text("Library Items (Click to edit)")
            with dpg.table(header_row=True, resizable=True, policy=dpg.mvTable_SizingStretchProp, tag="food_table_list"):
                dpg.add_table_column(label="Name")
                dpg.add_table_column(label="Cal/100")
                dpg.add_table_column(label="P/C/F")
                dpg.add_table_column(label="Serv")
        
        # RIGHT SIDE: The Form
        with dpg.child_window(width=250):
            dpg.add_text("Food Editor")
            dpg.add_input_text(label="Name", tag="edit_name")
            dpg.add_input_float(label="Cals/100g", tag="edit_cal", format="%.1f")
            dpg.add_input_float(label="Prot/100g", tag="edit_pro", format="%.1f")
            dpg.add_input_float(label="Carb/100g", tag="edit_cho", format="%.1f")
            dpg.add_input_float(label="Fat/100g", tag="edit_fat", format="%.1f")
            dpg.add_input_float(label="Serving (g)", tag="edit_serv", format="%.1f")

            save_btn = dpg.add_button(label="SAVE / ADD NEW", width=-1, callback=save_food)
            delete_btn = dpg.add_button(label="DELETE SELECTED", width=-1, callback=delete_food)
            dpg.add_button(label="CLEAR FORM", width=-1, callback=clear_editor)
            dpg.add_spacer(height=20)
            dpg.add_button(label="IMPORT CSV", width=-1, callback=import_from_csv)
            dpg.add_button(label="EXPORT CSV", width=-1, callback=export_to_csv)
            
            # 2. Bind the themes to those specific buttons
            dpg.bind_item_theme(save_btn, green_button_theme)
            dpg.bind_item_theme(delete_btn, red_button_theme)

with dpg.window(label="Log Meal", tag="eat_window", modal=True, show=False, width=400):
    dpg.add_text("Search Food:")
    dpg.add_input_text(callback=lambda s, a: update_food_listbox(a))
    
    dpg.add_listbox(label="Select Food", tag="eat_food_selection", num_items=6, width=-1)
    
    dpg.add_separator()
    
    with dpg.group(horizontal=True):
        dpg.add_input_float(label="Quantity", tag="eat_quantity", width=150, default_value=1.0)
        dpg.add_radio_button(["Grams", "Servings"], tag="eat_unit", default_value="Servings", horizontal=True)
    
    dpg.add_spacer(height=10)
    with dpg.group(horizontal=True):
        btn_confirm = dpg.add_button(label="CONFIRM EAT", width=150, callback=confirm_eat)
        btn_cancel = dpg.add_button(label="CANCEL", width=150, callback=lambda: dpg.configure_item("eat_window", show=False))
        
        dpg.bind_item_theme(btn_confirm, green_button_theme) # Using your existing green theme

dpg.create_viewport(title='MacroTracker', width=500, height=600)
dpg.setup_dearpygui()
dpg.show_viewport()
dpg.set_primary_window("main_window", True)

# Initial refresh to show data on startup
refresh_dashboard_ui()

dpg.start_dearpygui()
dpg.destroy_context()
