
THEME = {
    "bg": "#0b0f19",           # Deep Navy/Black Background
    "panel": "#111625",        # Slightly Lighter Panel
    "border": "#1e293b",       # Subtle Border
    "primary": "#38bdf8",      # Neon Blue
    "danger": "#fb7185",       # Soft Red
    "success": "#34d399",      # Emerald Green
    "text": "#e2e8f0",         # Off-White Text
    "text_dim": "#94a3b8",     # Dimmed Text
    "font_main": "Segoe UI",
    "font_tech": "Consolas"
}

# --- MAIN STYLESHEET ---
STYLESHEET = f"""
    QMainWindow {{ background-color: {THEME['bg']}; }}
    QWidget {{ color: {THEME['text']}; font-family: '{THEME['font_main']}'; font-size: 14px; }}
    
    /* PANEL STYLING */
    QFrame#Panel {{ 
        background-color: {THEME['panel']}; 
        border: 1px solid {THEME['border']}; 
        border-radius: 12px; 
    }}
    
    /* INPUT FIELDS */
    QLineEdit {{
        background-color: #0f172a;
        border: 1px solid {THEME['border']};
        border-radius: 6px;
        padding: 10px;
        color: #fff;
        font-family: '{THEME['font_tech']}';
    }}
    QLineEdit:focus {{ border: 1px solid {THEME['primary']}; }}

    /* BUTTONS */
    QPushButton {{
        background-color: #1e293b;
        border: 1px solid {THEME['border']};
        border-radius: 6px;
        padding: 10px 20px;
        font-weight: bold;
    }}
    QPushButton:hover {{ background-color: #334155; border: 1px solid {THEME['primary']}; }}
    
    QPushButton#Danger {{ 
        background-color: #450a0a; 
        border: 1px solid {THEME['danger']}; 
        color: {THEME['danger']}; 
    }}
    QPushButton#Danger:hover {{ background-color: {THEME['danger']}; color: white; }}
    
    QPushButton#Primary {{ 
        background-color: #0c4a6e; 
        border: 1px solid {THEME['primary']}; 
        color: {THEME['primary']}; 
    }}
    QPushButton#Primary:hover {{ background-color: {THEME['primary']}; color: white; }}

    /* SIDEBAR NAVIGATION */
    QPushButton#NavBtn {{
        text-align: left;
        padding-left: 20px;
        background-color: transparent;
        border: none;
        border-left: 3px solid transparent;
        font-size: 15px;
        color: {THEME['text_dim']};
    }}
    QPushButton#NavBtn:hover {{ background-color: #1e293b; color: white; }}
    QPushButton#NavBtn:checked {{ 
        background-color: #1e293b; 
        color: {THEME['primary']}; 
        border-left: 3px solid {THEME['primary']};
    }}

    /* TABLES */
    QTableWidget {{
        background-color: {THEME['panel']};
        border: 1px solid {THEME['border']};
        gridline-color: transparent;
        font-family: '{THEME['font_tech']}';
        font-size: 13px;
    }}
    QTableWidget::item {{ padding: 5px; border-bottom: 1px solid #1e293b; }}
    QTableWidget::item:selected {{ background-color: #1e3a8a; }}
    QHeaderView::section {{
        background-color: #0f172a;
        padding: 8px;
        border: none;
        font-weight: bold;
        color: {THEME['primary']};
        text-transform: uppercase;
    }}
"""