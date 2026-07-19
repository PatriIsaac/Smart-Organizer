import customtkinter as ctk
import os
import threading
import json
import sqlite3

class HistoryView(ctk.CTkFrame):
    def __init__(self, master, app_ref, **kwargs):
        super().__init__(master, **kwargs)
        self.app = app_ref
        self.checkbox_vars = []
        
        self.grid_rowconfigure(2, weight=1)
        self.grid_columnconfigure(0, weight=1)
        
        # Header
        self.title_label = ctk.CTkLabel(
            self, 
            text="Historial de Operaciones", 
            font=ctk.CTkFont(size=24, weight="bold")
        )
        self.title_label.grid(row=0, column=0, padx=20, pady=(20, 10), sticky="w")
        
        # Botones superiores
        self.btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.btn_frame.grid(row=1, column=0, padx=20, pady=5, sticky="ew")
        
        self.btn_refresh = ctk.CTkButton(self.btn_frame, text="Actualizar Historial", width=120, command=self.load_history)
        self.btn_refresh.pack(side="left", padx=(0, 10))
        
        self.btn_clear = ctk.CTkButton(self.btn_frame, text="Limpiar Historial Completo", width=120, fg_color="darkred", hover_color="red", command=self.on_clear_clicked)
        self.btn_clear.pack(side="left", padx=(0, 20))
        
        self.btn_all = ctk.CTkButton(self.btn_frame, text="Seleccionar Todos", width=120, command=lambda: self.set_all(True), state="disabled")
        self.btn_all.pack(side="left", padx=(0, 10))
        
        self.btn_none = ctk.CTkButton(self.btn_frame, text="Seleccionar Ninguno", width=120, command=lambda: self.set_all(False), state="disabled")
        self.btn_none.pack(side="left", padx=(0, 10))
        
        self.btn_undo_selected = ctk.CTkButton(self.btn_frame, text="Deshacer Seleccionados", width=140, fg_color="darkorange", hover_color="orange", command=self.on_undo_selected_clicked, state="disabled")
        self.btn_undo_selected.pack(side="left")
        
        # Tabla
        self.table_frame = ctk.CTkScrollableFrame(self)
        self.table_frame.grid(row=2, column=0, padx=20, pady=(10, 20), sticky="nsew")
        
        self.load_history()
        
    def _create_row(self, row, op_id, timestamp, filename, source, dest, status, is_header=False):
        font = ctk.CTkFont(weight="bold") if is_header else None
        
        if not is_header:
            if len(filename) > 25: 
                filename = filename[:22] + "..."
                
            src_folder = os.path.basename(os.path.dirname(source))
            dst_folder = os.path.basename(os.path.dirname(dest))
            
            if len(src_folder) > 15: src_folder = src_folder[:12] + "..."
            if len(dst_folder) > 15: dst_folder = dst_folder[:12] + "..."
            
            if timestamp:
                timestamp = str(timestamp).split(".")[0]
        else:
            src_folder = source
            dst_folder = dest
            
        if is_header or op_id is None or status != "SUCCESS":
            l0 = ctk.CTkLabel(self.table_frame, text=timestamp, font=font, anchor="w")
            l0.grid(row=row, column=0, sticky="ew", padx=5, pady=2)
        else:
            var = ctk.BooleanVar(value=False)
            chk = ctk.CTkCheckBox(self.table_frame, text=timestamp, font=font, variable=var, command=self.update_buttons)
            chk.grid(row=row, column=0, sticky="ew", padx=5, pady=2)
            self.checkbox_vars.append((op_id, var))
            
        l1 = ctk.CTkLabel(self.table_frame, text=filename, font=font, anchor="w")
        l1.grid(row=row, column=1, sticky="ew", padx=5, pady=2)
        
        l2 = ctk.CTkLabel(self.table_frame, text=src_folder, font=font, anchor="w")
        l2.grid(row=row, column=2, sticky="ew", padx=5, pady=2)
        
        l3 = ctk.CTkLabel(self.table_frame, text=dst_folder, font=font, anchor="w")
        l3.grid(row=row, column=3, sticky="ew", padx=5, pady=2)
        
        l4 = ctk.CTkLabel(self.table_frame, text=status, font=font)
        l4.grid(row=row, column=4, sticky="ew", padx=5, pady=2)
        
        if is_header:
            l5 = ctk.CTkLabel(self.table_frame, text="Revertir", font=font)
            l5.grid(row=row, column=5, sticky="ew", padx=5, pady=2)
            
            self.table_frame.grid_columnconfigure(0, weight=2)
            self.table_frame.grid_columnconfigure(1, weight=3)
            self.table_frame.grid_columnconfigure(2, weight=2)
            self.table_frame.grid_columnconfigure(3, weight=2)
            self.table_frame.grid_columnconfigure(4, weight=1)
            self.table_frame.grid_columnconfigure(5, weight=1)
        else:
            if status == "SUCCESS":
                btn_undo = ctk.CTkButton(
                    self.table_frame, text="Deshacer", width=60, height=24, 
                    fg_color="darkred", hover_color="red",
                    command=lambda id=op_id: self.on_undo_clicked(id)
                )
                btn_undo.grid(row=row, column=5, pady=2)
            else:
                l5 = ctk.CTkLabel(self.table_frame, text="-", font=font)
                l5.grid(row=row, column=5, sticky="ew", padx=5, pady=2)

    def set_all(self, state):
        for _, var in self.checkbox_vars:
            var.set(state)
        self.update_buttons()

    def update_buttons(self):
        selected = sum(1 for _, var in self.checkbox_vars if var.get())
        if selected > 0:
            self.btn_undo_selected.configure(state="normal", text=f"Deshacer ({selected})")
        else:
            self.btn_undo_selected.configure(state="disabled", text="Deshacer Seleccionados")

    def load_history(self):
        self.checkbox_vars.clear()
        for widget in self.table_frame.winfo_children():
            widget.destroy()
            
        self._create_row(0, None, "Fecha/Hora", "Archivo", "De (Carpeta)", "A (Carpeta)", "Estado", is_header=True)
        
        operations = self.app.undo_engine.get_recent_operations(50)
        
        if not operations:
            self._create_row(1, None, "-", "No hay operaciones recientes.", "-", "-", "-")
            self.btn_all.configure(state="disabled")
            self.btn_none.configure(state="disabled")
            self.update_buttons()
            return
            
        row_idx = 1
        for op in operations:
            self._create_row(
                row_idx, 
                op['id'], 
                op.get('timestamp', 'N/A'), 
                op['filename'], 
                op['source_path'], 
                op['destination_path'], 
                op['status']
            )
            row_idx += 1
            
        if len(self.checkbox_vars) > 0:
            self.btn_all.configure(state="normal")
            self.btn_none.configure(state="normal")
        else:
            self.btn_all.configure(state="disabled")
            self.btn_none.configure(state="disabled")
            
        self.update_buttons()

    def on_undo_selected_clicked(self):
        to_undo = [op_id for op_id, var in self.checkbox_vars if var.get()]
        if not to_undo: return
        
        self.btn_undo_selected.configure(state="disabled", text="Deshaciendo...")
        self.btn_all.configure(state="disabled")
        self.btn_none.configure(state="disabled")
        self.btn_refresh.configure(state="disabled")
        
        def _do_undo_mass():
            for op_id in to_undo:
                self.app.undo_engine.undo_operation(op_id)
            self.after(0, self._undo_mass_complete)
            
        threading.Thread(target=_do_undo_mass, daemon=True).start()
        
    def _undo_mass_complete(self):
        self.btn_refresh.configure(state="normal")
        self.load_history()

    def on_undo_clicked(self, op_id):
        def _do_undo():
            success = self.app.undo_engine.undo_operation(op_id)
            if success:
                self.after(0, self.load_history)
                
        threading.Thread(target=_do_undo, daemon=True).start()

    def on_clear_clicked(self):
        def _do_clear():
            success = self.app.database.clear_history()
            if success:
                self.after(0, self.load_history)
                
        threading.Thread(target=_do_clear, daemon=True).start()
