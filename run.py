import sys
from src.cli import main as cli_main
from src.gui import launch_gui   # (when GUI is ready)

if __name__ == "__main__":
    if len(sys.argv) > 1:
        cli_main()  # run CLI mode
    else:
        launch_gui()  # run GUI mode


