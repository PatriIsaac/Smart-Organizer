import customtkinter as ctk
from tkinter import filedialog, ttk, messagebox
import threading
import os

class DashboardView(ctk.CTkFrame):
    def __init__(self, master, app_ref, **kwargs):
        super().__init__(master, **kwargs)
        self.app = app_ref
        
        # Configurar grid
        self.grid_rowconfigure(2, weight=1)
        self.grid_columnconfigure((0, 1), weight=1)
        
        # Título
        self.title_label = ctk.CTkLabel(
            self, 
            text="Dashboard", 
            font=ctk.CTkFont(size=24, weight="bold")
        )
        self.title_label.grid(row=0, column=0, columnspan=2, padx=20, pady=(20, 10), sticky="w")
        
        # Resumen general
        self.summary_frame = ctk.CTkFrame(self)
        self.summary_frame.grid(row=1, column=0, padx=20, pady=10, sticky="nsew")
        
        ctk.CTkLabel(self.summary_frame, text="Último Escaneo", font=ctk.CTkFont(size=18, weight="bold")).pack(pady=10)
        self.lbl_size = ctk.CTkLabel(self.summary_frame, text="Espacio analizado: -")
        self.lbl_size.pack(pady=5)
        self.lbl_files = ctk.CTkLabel(self.summary_frame, text="Archivos: -")
        self.lbl_files.pack(pady=5)
        self.lbl_folders = ctk.CTkLabel(self.summary_frame, text="Carpetas: -")
        self.lbl_folders.pack(pady=5)
        
        # Acciones Rápidas
        self.actions_frame = ctk.CTkFrame(self)
        self.actions_frame.grid(row=1, column=1, padx=20, pady=10, sticky="nsew")
        
        ctk.CTkLabel(self.actions_frame, text="Acciones Rápidas", font=ctk.CTkFont(size=18, weight="bold")).pack(pady=10)
        self.btn_scan = ctk.CTkButton(self.actions_frame, text="Escanear Carpeta", fg_color="#9DFF00", text_color="#000000", hover_color="#B4FF33", command=self.on_scan_clicked)
        self.btn_scan.pack(pady=10)
        
        self.lbl_status = ctk.CTkLabel(self.actions_frame, text="")
        self.lbl_status.pack(pady=10)

        # Vista de Árbol
        self.tree_frame = ctk.CTkFrame(self)
        self.tree_frame.grid(row=2, column=0, columnspan=2, padx=20, pady=10, sticky="nsew")
        self.tree_frame.grid_rowconfigure(0, weight=1)
        self.tree_frame.grid_columnconfigure(0, weight=1)
        
        self.setup_treeview()

    def setup_treeview(self):
        style = ttk.Style()
        style.theme_use("default")
        style.configure("Treeview", 
                        background="#1A1D27", 
                        foreground="#FFFFFF", 
                        fieldbackground="#1A1D27", 
                        borderwidth=0,
                        rowheight=25)
        style.map('Treeview', background=[('selected', '#9DFF00')], foreground=[('selected', '#000000')])
        
        self.tree_scroll = ctk.CTkScrollbar(self.tree_frame)
        self.tree_scroll.grid(row=0, column=1, sticky="ns")
        
        self.tree = ttk.Treeview(self.tree_frame, yscrollcommand=self.tree_scroll.set, selectmode="browse")
        self.tree.grid(row=0, column=0, sticky="nsew")
        self.tree_scroll.configure(command=self.tree.yview)
        
        self.tree.heading("#0", text="Estructura de Archivos (Doble clic para renombrar)", anchor="w")
        
        self.tree.bind("<Double-1>", self.on_item_double_click)
        self.tree_nodes = {}

    def on_scan_clicked(self):
        folder = filedialog.askdirectory(title="Selecciona una carpeta para escanear")
        if folder:
            self.lbl_status.configure(text="Escaneando...")
            self.btn_scan.configure(state="disabled")
            
            # Ejecutar el escáner del motor core
            self.app.scanner.scan_directory(
                folder, 
                progress_callback=self.on_scan_progress, 
                completion_callback=self.on_scan_complete
            )

    def on_scan_progress(self, stats):
        self.after(0, self._update_ui, stats, f"Escaneando... {stats['file_count']} archivos")
        
    def on_scan_complete(self, stats):
        if "error" in stats:
            self.after(0, lambda: self.lbl_status.configure(text=f"Error: {stats['error']}"))
        else:
            self.after(0, lambda: self._update_ui(stats, "Escaneo Completado!"))
            self.after(0, lambda: self._populate_tree(stats))
            
        self.after(0, lambda: self.btn_scan.configure(state="normal"))

    def _update_ui(self, stats, status_text):
        size_mb = stats.get('total_size', 0) / (1024*1024)
        self.lbl_size.configure(text=f"Espacio analizado: {size_mb:.2f} MB")
        self.lbl_files.configure(text=f"Archivos: {stats.get('file_count', 0)}")
        self.lbl_folders.configure(text=f"Carpetas: {stats.get('folder_count', 0)}")
        self.lbl_status.configure(text=status_text)

    def _populate_tree(self, stats):
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        self.tree_nodes.clear()
        
        base_path = stats.get("base_path", "")
        if not base_path: return
        
        items = stats.get("items", [])
        if not items: return
        
        root_name = os.path.basename(base_path) or base_path
        root_id = self.tree.insert("", "end", text=root_name, open=True, values=(base_path,))
        self.tree_nodes[base_path] = root_id
        
        # Ordenar: Carpetas primero, luego alfabéticamente
        items.sort(key=lambda x: (not x["is_dir"], x["path"].lower()))
        
        # Solo mostraremos hasta 2000 nodos en UI por rendimiento aunque capte 5000
        for item in items[:2000]:
            path = item["path"]
            parent_dir = os.path.dirname(path)
            name = os.path.basename(path)
            
            parent_id = self.tree_nodes.get(parent_dir)
            if not parent_id: 
                # Si por alguna razon el padre no fue registrado (carpetas saltadas), lo colgamos del root
                parent_id = root_id
                
            node_id = self.tree.insert(parent_id, "end", text=name, values=(path,))
            self.tree_nodes[path] = node_id

    def on_item_double_click(self, event):
        item_id = self.tree.selection()
        if not item_id: return
        
        item_id = item_id[0]
        values = self.tree.item(item_id, "values")
        if not values: return
        
        old_path = values[0]
        old_name = os.path.basename(old_path)
        
        is_dir = os.path.isdir(old_path)
        if is_dir:
            name_without_ext = old_name
            ext = ""
        else:
            name_without_ext, ext = os.path.splitext(old_name)
        
        dialog = ctk.CTkInputDialog(text=f"Renombrar '{name_without_ext}' a:", title="Renombrar")
        new_name_input = dialog.get_input()
        
        if new_name_input and new_name_input != name_without_ext:
            new_name = new_name_input + ext
            new_path = os.path.join(os.path.dirname(old_path), new_name)
            try:
                os.rename(old_path, new_path)
                self.tree.item(item_id, text=new_name, values=(new_path,))
                
                if old_path in self.tree_nodes:
                    self.tree_nodes[new_path] = self.tree_nodes.pop(old_path)
            except Exception as e:
                messagebox.showerror("Error", f"No se pudo renombrar:\n{e}")
