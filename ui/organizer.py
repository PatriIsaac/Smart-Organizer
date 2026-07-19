import customtkinter as ctk
from tkinter import filedialog
import threading
import time
import os
import json

class OrganizerView(ctk.CTkFrame):
    def __init__(self, master, app_ref, **kwargs):
        super().__init__(master, **kwargs)
        self.app = app_ref
        self.current_preview = []
        self.checkbox_vars = []
        
        self.grid_rowconfigure(4, weight=1)
        self.grid_columnconfigure(0, weight=1)
        
        # Header
        self.title_label = ctk.CTkLabel(
            self, 
            text="Organizador Automático", 
            font=ctk.CTkFont(size=24, weight="bold")
        )
        self.title_label.grid(row=0, column=0, padx=20, pady=(20, 10), sticky="w")
        
        # Controles superiores
        self.control_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.control_frame.grid(row=1, column=0, padx=20, pady=5, sticky="ew")
        
        self.btn_select = ctk.CTkButton(self.control_frame, text="1. Seleccionar Carpeta", command=self.on_select_folder)
        self.btn_select.grid(row=0, column=0, padx=(0, 10))
        
        self.lbl_path = ctk.CTkLabel(self.control_frame, text="Ninguna carpeta seleccionada", text_color="gray50")
        self.lbl_path.grid(row=0, column=1, sticky="w")
        
        self.btn_execute = ctk.CTkButton(self.control_frame, text="2. Confirmar y Organizar", state="disabled", command=self.on_execute, fg_color="#9DFF00", text_color="#000000", hover_color="#B4FF33")
        self.btn_execute.grid(row=0, column=2, padx=(10, 0))
        
        # Opciones
        self.options_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.options_frame.grid(row=2, column=0, padx=20, pady=(5,0), sticky="ew")
        
        self.chk_recursive_var = ctk.BooleanVar(value=True)
        self.chk_recursive = ctk.CTkCheckBox(self.options_frame, text="Incluir subcarpetas", variable=self.chk_recursive_var, command=self.on_option_changed)
        self.chk_recursive.pack(side="left", padx=(0, 20))
        
        self.chk_inplace_var = ctk.BooleanVar(value=False)
        self.chk_inplace = ctk.CTkCheckBox(self.options_frame, text="Organizar dentro de esta misma carpeta", variable=self.chk_inplace_var, command=self.on_option_changed)
        self.chk_inplace.pack(side="left")
        
        self._load_preferences()
        
        # Botones de selección masiva
        self.selection_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.selection_frame.grid(row=3, column=0, padx=20, pady=(10,0), sticky="ew")
        
        self.btn_all = ctk.CTkButton(self.selection_frame, text="Seleccionar Todos", width=120, command=lambda: self.set_all(True), state="disabled")
        self.btn_all.pack(side="left", padx=(0, 10))
        
        self.btn_none = ctk.CTkButton(self.selection_frame, text="Seleccionar Ninguno", width=120, command=lambda: self.set_all(False), state="disabled")
        self.btn_none.pack(side="left")
        
        # Área de tabla / vista previa
        self.table_frame = ctk.CTkScrollableFrame(self)
        self.table_frame.grid(row=4, column=0, padx=20, pady=(10, 20), sticky="nsew")
        
        # Encabezados de tabla
        self._create_row(self.table_frame, 0, "Archivo", "Acción", "Destino", is_header=True)
        
    def _create_row(self, parent, row, col1, col2, col3, is_header=False, item_data=None):
        font = ctk.CTkFont(weight="bold") if is_header else None
        
        if is_header or item_data is None:
            l1 = ctk.CTkLabel(parent, text=col1, font=font, anchor="w")
            l1.grid(row=row, column=0, sticky="ew", padx=5, pady=2)
        else:
            var = ctk.BooleanVar(value=True)
            chk = ctk.CTkCheckBox(parent, text=col1, font=font, variable=var, command=self.update_execute_button)
            chk.grid(row=row, column=0, sticky="ew", padx=5, pady=2)
            self.checkbox_vars.append((item_data, var))
        
        l2 = ctk.CTkLabel(parent, text=col2, font=font)
        l2.grid(row=row, column=1, sticky="ew", padx=5, pady=2)
        
        l3 = ctk.CTkLabel(parent, text=col3, font=font, anchor="w")
        l3.grid(row=row, column=2, sticky="ew", padx=5, pady=2)
        
        if is_header:
            parent.grid_columnconfigure(0, weight=2)
            parent.grid_columnconfigure(1, weight=1)
            parent.grid_columnconfigure(2, weight=3)

    def set_all(self, state):
        for _, var in self.checkbox_vars:
            var.set(state)
        self.update_execute_button()

    def update_execute_button(self):
        selected_count = sum(1 for _, var in self.checkbox_vars if var.get())
        if selected_count == 0:
            self.btn_execute.configure(state="disabled", text="2. Confirmar (0 archivos)")
        else:
            self.btn_execute.configure(state="normal", text=f"2. Confirmar ({selected_count} archivos)")

    def _load_preferences(self):
        try:
            path = "config/settings.json"
            if os.path.exists(path):
                with open(path, 'r', encoding='utf-8') as f:
                    settings = json.load(f)
                    self.chk_recursive_var.set(settings.get("organizer_recursive", True))
                    self.chk_inplace_var.set(settings.get("organizer_inplace", False))
        except Exception as e:
            print(f"Error cargando preferencias: {e}")

    def on_option_changed(self):
        recursive = self.chk_recursive_var.get()
        in_place = self.chk_inplace_var.get()
        
        # Guardar persistencia
        try:
            path = "config/settings.json"
            if os.path.exists(path):
                with open(path, 'r', encoding='utf-8') as f:
                    settings = json.load(f)
                settings["organizer_recursive"] = recursive
                settings["organizer_inplace"] = in_place
                with open(path, 'w', encoding='utf-8') as f:
                    json.dump(settings, f, indent=4)
        except Exception as e:
            print(f"Error guardando preferencias: {e}")
            
        folder = self.lbl_path.cget("text")
        if folder and folder != "Ninguna carpeta seleccionada":
            self._clear_table()
            self._create_row(self.table_frame, 1, "Recalculando vista previa...", "", "")
            threading.Thread(target=self._generate_preview, args=(folder, recursive, in_place), daemon=True).start()

    def on_select_folder(self):
        folder = filedialog.askdirectory(title="Selecciona la carpeta a organizar")
        if folder:
            self.lbl_path.configure(text=folder)
            self.btn_select.configure(state="disabled")
            self._clear_table()
            self._create_row(self.table_frame, 1, "Generando vista previa...", "", "")
            
            recursive = self.chk_recursive_var.get()
            in_place = self.chk_inplace_var.get()
            threading.Thread(target=self._generate_preview, args=(folder, recursive, in_place), daemon=True).start()

    def _clear_table(self):
        self.checkbox_vars.clear()
        for widget in self.table_frame.winfo_children():
            widget.destroy()
        self._create_row(self.table_frame, 0, "Archivo", "Regla/Acción", "Destino", is_header=True)

    def _generate_preview(self, folder, recursive, in_place):
        self.current_preview = self.app.preview_engine.generate_preview(folder, recursive, in_place)
        self.after(0, self._render_preview)
        
    def _render_preview(self):
        self._clear_table()
        
        row_idx = 1
        for item in self.current_preview:
            if item["action"] != "skip":
                dest_name = os.path.basename(os.path.normpath(item["destination"]))
                self._create_row(self.table_frame, row_idx, item["filename"], item["rule_name"], item["destination"], item_data=item)
                row_idx += 1
                
        if len(self.checkbox_vars) == 0:
            self._create_row(self.table_frame, 1, "Ningún archivo coincide con las reglas actuales.", "", "")
            self.btn_execute.configure(state="disabled", text="2. Confirmar y Organizar")
            self.btn_all.configure(state="disabled")
            self.btn_none.configure(state="disabled")
        else:
            self.btn_all.configure(state="normal")
            self.btn_none.configure(state="normal")
            self.update_execute_button()
            
        self.btn_select.configure(state="normal")

    def on_execute(self):
        self.btn_execute.configure(state="disabled", text="Organizando...")
        self.btn_select.configure(state="disabled")
        self.btn_all.configure(state="disabled")
        self.btn_none.configure(state="disabled")
        
        # Filtramos solo los archivos que tienen el checkbox marcado
        files_to_move = [item for item, var in self.checkbox_vars if var.get()]
        
        threading.Thread(target=self._run_organization, args=(files_to_move,), daemon=True).start()
        
    def _run_organization(self, files_to_move):
        success_count = 0
        for item in files_to_move:
            if item["action"] == "move":
                if self.app.organizer.safe_move(item["source"], item["destination"]):
                    success_count += 1
            elif item["action"] == "copy":
                if self.app.organizer.safe_copy(item["source"], item["destination"]):
                    success_count += 1
                    
        self.after(0, lambda: self._organization_complete(success_count, len(files_to_move)))
        
    def _organization_complete(self, success_count, total_count):
        self._clear_table()
        self._create_row(self.table_frame, 0, f"¡Éxito! Se organizaron {success_count} de {total_count} seleccionados.", "", "", is_header=True)
        
        self.btn_select.configure(state="normal")
        self.btn_execute.configure(text="2. Confirmar y Organizar")
