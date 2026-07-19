import eel
import logging
import threading
from pathlib import Path
import tkinter as tk
from tkinter import filedialog
import os

from database.database import Database
from core.scanner import FileScanner
from core.rules import RuleEngine
from core.preview import PreviewEngine
from core.organizer import FileOrganizer
from core.undo import UndoEngine
from core.duplicate_finder import DuplicateFinder
from core.statistics import StatisticsEngine

# Setup basic logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Core Instances
db = Database()
scanner = FileScanner()
rule_engine = RuleEngine(db)
preview_engine = PreviewEngine(rule_engine)
organizer = FileOrganizer(db)
undo_engine = UndoEngine(db)
duplicate_finder = DuplicateFinder()

# Eel expose functions

@eel.expose
def select_folder():
    """Abre un diálogo nativo para seleccionar carpeta y devuelve la ruta."""
    root = tk.Tk()
    root.withdraw()
    root.attributes('-topmost', True)
    folder = filedialog.askdirectory(title="Selecciona una carpeta")
    root.destroy()
    return folder

@eel.expose
def start_scan(folder_path):
    """Inicia el escaneo y notifica al frontend del progreso."""
    
    def on_progress(stats):
        # Llamar a una función de JS (debe estar definida en app.js)
        eel.update_scan_progress(stats)()
        
    def on_complete(stats):
        # Llamar a una función de JS
        eel.scan_complete(stats)()
        
    scanner.scan_directory(folder_path, progress_callback=on_progress, completion_callback=on_complete)
    return True

@eel.expose
def generate_preview(folder, recursive, in_place):
    return preview_engine.generate_preview(folder, recursive, in_place)

@eel.expose
def execute_organization(files_to_move):
    success_count = 0
    for item in files_to_move:
        if item["action"] == "move":
            if organizer.safe_move(item["source"], item["destination"]):
                success_count += 1
        elif item["action"] == "copy":
            if organizer.safe_copy(item["source"], item["destination"]):
                success_count += 1
    return {"success": success_count, "total": len(files_to_move)}

@eel.expose
def get_history():
    return db.get_history(limit=50)

@eel.expose
def undo_operation(op_id):
    return undo_engine.undo_operation(op_id)

@eel.expose
def clear_history():
    with db._get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM history")
        conn.commit()
    return True

@eel.expose
def rename_item(old_path, new_name):
    try:
        old_p = Path(old_path)
        if not old_p.exists():
            return {"success": False, "error": "El archivo no existe."}
            
        # Determinar si es archivo o carpeta para manejar la extensión
        if old_p.is_file():
            ext = old_p.suffix
            # Asegurar que el nuevo nombre tenga la extensión original
            if not new_name.endswith(ext):
                new_name += ext
                
        new_p = old_p.parent / new_name
        
        if new_p.exists():
            return {"success": False, "error": "Ya existe un archivo con ese nombre."}
            
        os.rename(old_p, new_p)
        return {"success": True, "new_path": str(new_p)}
    except Exception as e:
        return {"success": False, "error": str(e)}

@eel.expose
def undo_multiple_operations(op_ids):
    success_count = 0
    for op_id in op_ids:
        if undo_engine.undo_operation(op_id):
            success_count += 1
    return {"success": True, "count": success_count}

@eel.expose
def get_custom_rules():
    rules_out = []
    for r in rule_engine.rules:
        # Only show custom extension rules to the user, or show all? 
        # Better show only custom extension rules in the UI so they don't break default logic, or just show all rules.
        # Actually, let's just return all rules that have target_directory.
        rules_out.append({
            "id": r.id,
            "name": r.name,
            "target": Path(r.target_directory).name,
            "condition_type": r.condition_type,
            "condition_value": r.condition_value,
            "contains_text": r.contains_text
        })
    return rules_out

@eel.expose
def add_custom_rule(folder_name, extensions_str, contains_text=""):
    if contains_text.strip():
        extensions_str = f"{extensions_str}|contains:{contains_text.strip()}"
    success = rule_engine.add_rule(folder_name, "extensions", extensions_str, "move", folder_name)
    return success

@eel.expose
def update_custom_rule(rule_id, folder_name, extensions_str, contains_text=""):
    if contains_text.strip():
        extensions_str = f"{extensions_str}|contains:{contains_text.strip()}"
    success = rule_engine.update_rule(rule_id, folder_name, "extensions", extensions_str, "move", folder_name)
    return success

@eel.expose
def delete_custom_rule(rule_id):
    return rule_engine.delete_rule(rule_id)

def start_app():
    # Inicializa Eel apuntando a la carpeta 'web'
    eel.init('web')
    
    try:
        # Inicia la aplicación en modo App de Chrome/Edge
        eel.start('index.html', size=(1200, 800), port=8000, mode='chrome')
    except EnvironmentError:
        # Fallback si Chrome no está instalado
        eel.start('index.html', size=(1200, 800), port=8000, mode='edge')

if __name__ == '__main__':
    start_app()
