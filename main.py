import dearpygui.dearpygui as dpg
import os

# --- 1. CONFIGURATION & STATE ---
# In a full app, these would be loaded from your SQLite DB
state = {
    "targets": {"cal": 2000, "pro": 150, "cho": 200, "fat": 70},
    "eaten": {"cal": 500, "pro": 40, "cho": 50, "fat": 20} # Dummy data for visualization
}

def calculate_mifflin(weight, height, age, gender, activity=1.2):
    # Mifflin-St Jeor Formula
    gender_offset = 5 if gender == "Male" else -161
    bmr = (10 * weight) + (6.25 * height) - (5 * age) + gender_offset
    tdee = bmr * activity
    
    # Simple Macro Split: 30% Protein, 40% Carbs, 30% Fat
    return {
        "cal": tdee,
        "pro": (tdee * 0.30) / 4,
        "cho": (tdee * 0.40) / 4,
        "fat": (tdee * 0.30) / 9
    }

# --- 2. CALLBACKS ---

def save_settings_callback():
    # Get values from settings window
    w = dpg.get_value("set_weight")
    h = dpg.get_value("set_height")
    a = dpg.get_value("set_age")
    g = dpg.get_value("set_gender")
    
    # Calculate new needs
    new_targets = calculate_mifflin(w, h, a, g)
    state["targets"] = new_targets
    
    # Update Dashboard UI
    refresh_dashboard()
    
    # Close settings window
    dpg.configure_item("settings_window", show=False)

def refresh_dashboard():
    # Update progress bars (Current / Target)
    # We use min(..., 1.0) to ensure the bar doesn't break if you overeat
    dpg.set_value("pb_cal", state["eaten"]["cal"] / state["targets"]["cal"])
    dpg.set_value("pb_pro", state["eaten"]["pro"] / state["targets"]["pro"])
    dpg.set_value("pb_cho", state["eaten"]["cho"] / state["targets"]["cho"])
    dpg.set_value("pb_fat", state["eaten"]["fat"] / state["targets"]["fat"])
    
    # Update text labels
    dpg.set_value("lbl_cal", f"Calories: {int(state['eaten']['cal'])} / {int(state['targets']['cal'])} kcal")
    dpg.set_value("lbl_pro", f"Protein: {int(state['eaten']['pro'])}g / {int(state['targets']['pro'])}g")
    dpg.set_value("lbl_cho", f"Carbs: {int(state['eaten']['cho'])}g / {int(state['targets']['cho'])}g")
    dpg.set_value("lbl_fat", f"Fat: {int(state['eaten']['fat'])}g / {int(state['targets']['fat'])}g")

# --- 3. UI SETUP ---
dpg.create_context()

# FONT SETUP (Lilex)
with dpg.font_registry():
    # Adjust the path to where Lilex is on your system. 
    # Usually: /usr/share/fonts/ or C:\Windows\Fonts\
    try:
        # Looking for Lilex-Regular.ttf - update path as needed
        default_font = dpg.add_font("LilexNerdFontMono-Regular.ttf", 18) 
        dpg.bind_font(default_font)
    except:
        print("Lilex font not found in local directory, using default.")

# DASHBOARD WINDOW
with dpg.window(label="Macro Dashboard", tag="main_window", no_close=True, no_collapse=True):
    dpg.add_text("Daily Progress", color=[100, 150, 255])
    
    # Calories
    dpg.add_text("Calories: --", tag="lbl_cal")
    dpg.add_progress_bar(tag="pb_cal", width=-1, height=20)
    
    # Macros
    with dpg.group(horizontal=True):
        with dpg.group(width=180):
            dpg.add_text("Protein: --", tag="lbl_pro")
            dpg.add_progress_bar(tag="pb_pro", height=15)
            
            dpg.add_text("Carbs: --", tag="lbl_cho")
            dpg.add_progress_bar(tag="pb_cho", height=15)
            
            dpg.add_text("Fat: --", tag="lbl_fat")
            dpg.add_progress_bar(tag="pb_fat", height=15)

    dpg.add_spacer(height=20)
    
    with dpg.group(horizontal=True):
        dpg.add_button(label="EAT", width=100, height=40)
        dpg.add_button(label="ADD FOOD", width=100, height=40)
        dpg.add_button(label="SETTINGS", width=100, height=40, 
                       callback=lambda: dpg.configure_item("settings_window", show=True))

# SETTINGS WINDOW (Hidden by default)
with dpg.window(label="Settings", tag="settings_window", show=False, modal=True, width=300):
    dpg.add_combo(["Male", "Female"], label="Gender", tag="set_gender", default_value="Male")
    dpg.add_input_int(label="Age", tag="set_age", default_value=30)
    dpg.add_input_float(label="Height (cm)", tag="set_height", default_value=175.0)
    dpg.add_input_float(label="Weight (kg)", tag="set_weight", default_value=80.0)
    
    dpg.add_spacer(height=10)
    dpg.add_button(label="SAVE & RECALCULATE", callback=save_settings_callback, width=-1)

# --- 4. START APP ---
dpg.create_viewport(title='MacroTracker v1.0', width=450, height=500)
dpg.setup_dearpygui()
dpg.show_viewport()

# Initialize the UI with default values
refresh_dashboard()

# Set Main Window as the Primary Window (fills the viewport)
dpg.set_primary_window("main_window", True)

dpg.start_dearpygui()
dpg.destroy_context()
