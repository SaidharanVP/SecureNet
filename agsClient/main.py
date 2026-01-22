import sys
import ctypes
import os
from PyQt6.QtWidgets import QApplication
from ui.window import MainWindow
from core.kernel_hook import KernelHook

# Import the CLI Class from the correct file
from cli.terminal import FirewallCLI 

def is_admin():
    """Checks if the script is running with Administrator privileges."""
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False

def run_gui():
    """Launches the Graphical User Interface (PyQt6)."""
    print("[SYSTEM] Initializing GUI Mode...")
    app = QApplication(sys.argv)
    
    # Initialize the Kernel Hook (Backend Engine)
    engine = KernelHook()
    engine.start()
    
    # Launch the Main Window
    window = MainWindow(engine)
    window.show()
    
    # Start Event Loop
    sys.exit(app.exec())

def run_cli():
    """Launches the Command Line Interface (Rich Terminal)."""
    print("[SYSTEM] Initializing Command Line Interface...")
    try:
        # Initialize the CLI Engine
        cli = FirewallCLI()
        cli.run()
    except KeyboardInterrupt:
        print("\n[SYSTEM] Exiting...")
    except Exception as e:
        print(f"\n[ERROR] CLI Crash: {e}")

if __name__ == "__main__":
    # 1. Admin Check
    if not is_admin():
        print("[ERROR] Access Denied. Please run as Administrator.")
        # Attempt to restart the script with Admin rights
        ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, " ".join(sys.argv), None, 1)
        sys.exit()

    # 2. Clear Screen & Show Banner
    os.system('cls' if os.name == 'nt' else 'clear')
    print("="*50)
    print("   🛡️  SENTINEL AI FIREWALL v10.0")
    print("   [ Cyber-Defense & Traffic Analysis System ]")
    print("="*50)
    print("\n Select Operation Mode:")
    print(" [1] GUI Dashboard (Graphical Command Center)")
    print(" [2] CLI Monitor   (Live Hacker Terminal)")
    print("="*50)

    # 3. User Selection
    choice = input(" Enter Choice (1/2): ").strip()

    if choice == '1':
        run_gui()
    elif choice == '2':
        run_cli()
    else:
        print("[!] Invalid Selection. Exiting.")