"""Shared navy–teal visual tokens for the desktop interface."""

STYLESHEET = """
QMainWindow, QWidget#page { background: #f3f6f8; color: #173448; font-family: 'Segoe UI'; font-size: 13px; }
QLabel { color: #173448; }
QWidget#sidebar { background: #142f40; color: #e7f3f5; }
QWidget#sidebar QLabel { color: #e7f3f5; }
QLabel#brand { color: white; font-size: 19px; font-weight: 700; }
QLabel#brandSub { color: #a9c6ce; font-size: 10px; letter-spacing: 1px; }
QLabel#sidebarLabel { color: #a7c5ce; font-size: 10px; font-weight: 700; }
QPushButton#nav { text-align: left; padding: 11px 14px; border: 0; border-radius: 7px; color: #e7f3f5; background: transparent; }
QPushButton#nav:hover { background: #214a5b; }
QPushButton#nav:checked { background: #265b67; color: white; font-weight: 700; }
QWidget#topbar { background: #ffffff; border-bottom: 1px solid #e2e9ed; }
QLabel#eyebrow { color: #397d8b; font-size: 10px; font-weight: 700; }
QLabel#title { color: #143448; font-size: 24px; font-weight: 700; }
QLabel#subtle { color: #66808e; font-size: 12px; }
QLabel#metric { color: #123e50; font-size: 28px; font-weight: 700; }
QWidget#card { background: white; border: 1px solid #e1e9ed; border-radius: 10px; }
QWidget#hero { background: #e8f5f2; border: 1px solid #d7eae6; border-radius: 10px; }
QPushButton#primary { background: #087d80; color: white; border: 0; border-radius: 6px; padding: 9px 16px; font-weight: 700; }
QPushButton#primary:hover { background: #056a6d; }
QPushButton#secondary, QComboBox { background: white; color: #23485c; border: 1px solid #cfdee4; border-radius: 6px; padding: 8px 12px; }
QPushButton#secondary:hover { border-color: #087d80; }
QPushButton#selector { background: white; color: #2b5263; border: 1px solid #d2e0e6; border-radius: 7px; padding: 10px 14px; }
QPushButton#selector:checked { background: #e0f2ef; border-color: #7fc6c1; color: #096f70; font-weight: 700; }
QTabWidget::pane { border: 1px solid #e1e9ed; background: white; border-radius: 8px; }
QTabBar::tab { background: #e8eff2; padding: 10px 18px; margin-right: 2px; color: #284c5e; }
QTabBar::tab:selected { background: white; color: #087d80; font-weight: 700; }
QTableWidget { background: white; alternate-background-color: #f5f9fa; gridline-color: #e3ecef; color: #1b3d4c; selection-background-color: #d9efed; }
QHeaderView::section { background: #eaf2f5; color: #244a5b; padding: 7px; border: 0; border-right: 1px solid #dbe5e9; font-weight: 700; }
QProgressBar { border: 1px solid #d8e4e8; border-radius: 5px; background: #edf2f4; height: 12px; }
QProgressBar::chunk { background: #0b8584; border-radius: 5px; }
QPlainTextEdit { background: #ffffff; color: #173448; border: 1px solid #cfdee4; border-radius: 6px; padding: 6px; selection-background-color: #c7e9e4; }
QPlainTextEdit:read-only { background: #f7fafb; }
QCheckBox { color: #173448; spacing: 7px; }
"""
