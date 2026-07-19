import customtkinter as ctk
from tkinter import filedialog, messagebox
import json
import os
from pathlib import Path

class SettingsView(ctk.CTkFrame):
    def __init__(self, master, app_ref, **kwargs):
        super().__init__(master, **kwargs)
        self.app = app_ref
        
        self.grid_rowconfigure(2, weight=1)
        self.grid_columnconfigure((0, 1), weight=1)
        
        # Header
        self.title_label = ctk.CTkLabel(
            self, 
            text="Configuración de Reglas", 
            font=ctk.CTkFont(size=24, weight="bold")
        )
        self.title_label.grid(row=0, column=0, columnspan=2, padx=20, pady=(10, 10), sticky="w")
        
        # Panel Superior: Configuración General
        self.general_frame = ctk.CTkFrame(self)
        self.general_frame.grid(row=1, column=0, columnspan=2, padx=20, pady=5, sticky="ew")
        
        ctk.CTkLabel(self.general_frame, text="Carpeta Base de Organización (dentro de Documentos):").pack(side="left", padx=10, pady=10)
        
        self.entry_base_folder = ctk.CTkEntry(self.general_frame, width=200)
        self.entry_base_folder.pack(side="left", padx=10, pady=10)
        
        self.btn_save_base = ctk.CTkButton(self.general_frame, text="Actualizar Carpeta", command=self.on_save_base_folder)
        self.btn_save_base.pack(side="left", padx=10, pady=10)
        
        # Cargar nombre actual de la carpeta base
        self.current_base_folder = "SmartOrganizer"
        try:
            if os.path.exists("config/settings.json"):
                with open("config/settings.json", "r", encoding="utf-8") as f:
                    settings = json.load(f)
                    self.current_base_folder = settings.get("base_folder_name", "SmartOrganizer")
        except: pass
        self.entry_base_folder.insert(0, self.current_base_folder)
        
        # Panel Izquierdo: Lista de reglas actuales
        self.rules_frame = ctk.CTkFrame(self)
        self.rules_frame.grid(row=2, column=0, padx=(20, 10), pady=10, sticky="nsew")
        
        ctk.CTkLabel(self.rules_frame, text="Reglas Actuales", font=ctk.CTkFont(size=18, weight="bold")).pack(pady=10)
        
        self.rules_list_frame = ctk.CTkScrollableFrame(self.rules_frame, fg_color="transparent")
        self.rules_list_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Panel Derecho: Añadir nueva regla
        self.add_frame = ctk.CTkFrame(self)
        self.add_frame.grid(row=2, column=1, padx=(10, 20), pady=10, sticky="nsew")
        
        ctk.CTkLabel(self.add_frame, text="Añadir Nueva Regla", font=ctk.CTkFont(size=18, weight="bold")).pack(pady=10)
        
        # Formulario
        self.entry_name = ctk.CTkEntry(self.add_frame, placeholder_text="Nombre de la regla (ej: Mover PDFs)")
        self.entry_name.pack(pady=10, padx=20, fill="x")
        
        self.option_type = ctk.CTkOptionMenu(self.add_frame, values=["category", "extension"])
        self.option_type.pack(pady=10, padx=20, fill="x")
        self.option_type.set("category")
        
        self.entry_value = ctk.CTkEntry(self.add_frame, placeholder_text="Valor (ej: documentos o .pdf)")
        self.entry_value.pack(pady=10, padx=20, fill="x")
        
        self.target_dir = ""
        self.lbl_target = ctk.CTkLabel(self.add_frame, text="Destino: No seleccionado")
        self.lbl_target.pack(pady=5, padx=20, anchor="w")
        
        self.btn_target = ctk.CTkButton(self.add_frame, text="Seleccionar Carpeta Destino", command=self.on_select_target)
        self.btn_target.pack(pady=5, padx=20, fill="x")
        
        self.btn_save = ctk.CTkButton(self.add_frame, text="Guardar Regla", fg_color="green", hover_color="darkgreen", command=self.on_save_rule)
        self.btn_save.pack(pady=20, padx=20, fill="x")
        
        self.lbl_status = ctk.CTkLabel(self.add_frame, text="")
        self.lbl_status.pack(pady=5)
        
        self.load_rules_ui()

    def on_save_base_folder(self):
        new_name = self.entry_base_folder.get().strip()
        if not new_name: return
        
        if new_name == self.current_base_folder: return
        
        # Guardar en settings.json
        settings = {}
        try:
            if os.path.exists("config/settings.json"):
                with open("config/settings.json", "r", encoding="utf-8") as f:
                    settings = json.load(f)
        except: pass
        
        settings["base_folder_name"] = new_name
        
        with open("config/settings.json", "w", encoding="utf-8") as f:
            json.dump(settings, f, indent=4)
            
        # Actualizar las reglas en BD que apuntaban a la carpeta antigua
        old_path = str(Path.home() / "Documents" / self.current_base_folder)
        new_path = str(Path.home() / "Documents" / new_name)
        
        rules = self.app.rule_engine.rules
        for rule in rules:
            if rule.target_directory.startswith(old_path):
                # Reemplazar la ruta antigua por la nueva
                updated_target = rule.target_directory.replace(old_path, new_path, 1)
                
                # Actualizar en BD y en memoria (idealmente con un metodo en db, pero podemos ejecutar query directo para el MVP)
                with self.app.database._get_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute('UPDATE rules SET target_directory = ? WHERE id = ?', (updated_target, rule.id))
                    conn.commit()
                rule.target_directory = updated_target
                
        self.current_base_folder = new_name
        messagebox.showinfo("Actualizado", f"Carpeta base actualizada a '{new_name}'. Las reglas por defecto han sido ajustadas.")
        self.load_rules_ui()

    def load_rules_ui(self):
        for widget in self.rules_list_frame.winfo_children():
            widget.destroy()
            
        rules = self.app.rule_engine.rules
        if not rules:
            ctk.CTkLabel(self.rules_list_frame, text="No hay reglas configuradas.").pack(pady=20)
            return
            
        for rule in rules:
            row_frame = ctk.CTkFrame(self.rules_list_frame)
            row_frame.pack(fill="x", pady=5)
            
            lbl_name = ctk.CTkLabel(row_frame, text=f"• {rule.name} ({rule.condition_value})", font=ctk.CTkFont(weight="bold"))
            lbl_name.pack(side="left", padx=10, pady=5)
            
            btn_del = ctk.CTkButton(
                row_frame, text="Eliminar", width=60, fg_color="darkred", hover_color="red",
                command=lambda r_id=rule.id: self.on_delete_rule(r_id)
            )
            btn_del.pack(side="right", padx=10, pady=5)
            
            lbl_target = ctk.CTkLabel(row_frame, text=f"-> {rule.target_directory}", text_color="gray50")
            lbl_target.pack(side="left", padx=10, pady=5)

    def on_select_target(self):
        folder = filedialog.askdirectory(title="Selecciona la carpeta destino")
        if folder:
            self.target_dir = folder
            self.lbl_target.configure(text=f"Destino: {folder}")

    def on_save_rule(self):
        name = self.entry_name.get().strip()
        c_type = self.option_type.get()
        c_val = self.entry_value.get().strip().lower()
        
        if not name or not c_val or not self.target_dir:
            self.lbl_status.configure(text="Por favor, completa todos los campos.", text_color="red")
            return
            
        if c_type == "extension" and not c_val.startswith("."):
            c_val = "." + c_val
            
        success = self.app.rule_engine.add_rule(name, c_type, c_val, "move", self.target_dir)
        if success:
            self.lbl_status.configure(text="Regla guardada con éxito.", text_color="green")
            self.entry_name.delete(0, 'end')
            self.entry_value.delete(0, 'end')
            self.target_dir = ""
            self.lbl_target.configure(text="Destino: No seleccionado")
            self.load_rules_ui()
        else:
            self.lbl_status.configure(text="Error al guardar en Base de Datos.", text_color="red")

    def on_delete_rule(self, rule_id):
        self.app.rule_engine.delete_rule(rule_id)
        self.load_rules_ui()
