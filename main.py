from textual.app import App, ComposeResult
from textual.containers import Vertical
from textual.widgets import ProgressBar, Label, Static

class MacroTracker(App):
    CSS = """
    Screen {
            background: #F0F4F8;
            align: center middle;
    }

    #daily-intake-container {
        width: 60;
        height: auto;
        background: white;
        border: round #B0C4DE;
        padding: 2 4;
        color: #4682B4
    }

    #title {
        text-align: center;
        width: 100%;
        text-style: bold;
        margin-bottom: 1;
        color: #4682B4;
    }

    Label {
        margin-top: 1;
        color: #5A7D9A;
    }

    ProgressBar {
        width: 100%;
        margin-bottom: 1;
    }

    /* Styling the progress bar colors */
    ProgressBar > .progress--bar {
        color: #ADD8E6; /* Light Blue */
    }
    
    ProgressBar > .progress--percentage {
        color: #4682B4;
    }
    """
    def compose(self) -> ComposeResult:
        calorie_percent = 0
        protein_percent = 0
        carb_percent = 0
        fat_percent = 0

        with Vertical(id="daily-intake-container"):
            yield Static("DAILY INTAKE", id="title")

            yield Label("Calories")
            yield ProgressBar(id="calorie-bar", total=100, show_eta=False)
            
            yield Label("Protein")
            yield ProgressBar(id="protein-bar", total=100, show_eta=False)

            yield Label("Carbs")
            yield ProgressBar(id="carb-bar", total=100, show_eta=False)

            yield Label("Fat")
            yield ProgressBar(id="fat-bar", total=100, show_eta=False)

    def on_mount(self) -> None:
        """Called when the app starts. We initialize the progress bar values."""
        # Note: In a real app, these values would come from your logic/DB
        self.query_one("#calorie-bar", ProgressBar).progress = 12
        self.query_one("#protein-bar", ProgressBar).progress = 0
        self.query_one("#carb-bar", ProgressBar).progress = 0
        self.query_one("#fat-bar", ProgressBar).progress = 0

if __name__ == "__main__":
    app = MacroTracker()
    app.run()
