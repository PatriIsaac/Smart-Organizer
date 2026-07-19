import customtkinter as ctk
from tkinter import filedialog, messagebox
import threading
import os

class DuplicateView(ctk.CTkFrame):
    def __init__(self, master, app_ref, **kwargs):
        super().__init__(master, **kwargs)
        self.app = app_ref
        
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)
        
        self.title_label = ctk.CTkLabel(
            self, 
            text="Detector de Duplicados", 
            font=ctk.CTkFont(size=24, weight="bold")
        )
        self.title_label.grid(row=0, column=0, padx=20, pady=(20, 10), sticky="w")
        
        self.content_frame = ctk.CTkFrame(self)
        self.content_frame.grid(row=1, column=0, padx=20, pady=10, sticky="nsew")
        
        ctk.CTkLabel(self.content_frame, text="Encuentra archivos idénticos usando SHA-256.", font=ctk.CTkFont(size=14)).pack(pady=10)
        
        self.btn_scan = ctk.CTkButton(self.content_frame, text="Buscar Duplicados en...", fg_color="#9DFF00", text_color="#000000", hover_color="#B4FF33", command=self.on_find_clicked)
        self.btn_scan.pack(pady=10)
        
        self.lbl_status = ctk.CTkLabel(self.content_frame, text="")
        self.lbl_status.pack(pady=5)
        
        self.lbl_result = ctk.CTkLabel(self.content_frame, text="Resultados: -", justify="left")
        self.lbl_result.pack(pady=10)
        
        self.btn_delete = ctk.CTkButton(self.content_frame, text="Eliminar Copias Extra", state="disabled", fg_color="darkred", hover_color="red", command=self.on_delete_clicked)
        self.btn_delete.pack(pady=20)
        
        self.current_duplicates = {}

    def on_find_clicked(self):
        folder = filedialog.askdirectory(title="Selecciona una carpeta")
        if folder:
            self.lbl_status.configure(text="Buscando duplicados (puede demorar)...")
            self.btn_scan.configure(state="disabled")
            
            # Ejecutar en hilo separado para no bloquear UI
            threading.Thread(target=self._run_duplicate_scan, args=(folder,), daemon=True).start()

    def _run_duplicate_scan(self, folder):
        def progress(data):
            # Formatear el progreso
            if "total_to_hash" in data:
                text = f"{data['status']} ({data['hashed']}/{data['total_to_hash']})"
            else:
                text = f"{data['status']} {data['scanned']} archivos"
            self.after(0, lambda: self.lbl_status.configure(text=text))

        duplicates = self.app.duplicate_finder.find_duplicates(folder, progress_callback=progress)
        
        total_groups = len(duplicates)
        total_wasted_files = sum(len(paths)-1 for paths in duplicates.values())
        
        res_text = f"¡Escaneo finalizado!\nGrupos de duplicados: {total_groups}\nArchivos extra a eliminar: {total_wasted_files}"
        
        self.after(0, lambda: self.lbl_status.configure(text="Listo."))
        self.after(0, lambda: self.lbl_result.configure(text=res_text))
        self.after(0, lambda: self.btn_scan.configure(state="normal"))
        
        if total_wasted_files > 0:
            self.current_duplicates = duplicates
            self.after(0, lambda: self.btn_delete.configure(state="normal"))
        else:
            self.current_duplicates = {}
            self.after(0, lambda: self.btn_delete.configure(state="disabled"))

    def on_delete_clicked(self):
        # Confirmación
        confirm = messagebox.askyesno("Confirmar", "¿Estás seguro de que deseas eliminar todas las copias extra? Esta acción no se puede deshacer de forma sencilla y los borrará de tu disco duro.")
        if not confirm: return
        
        self.btn_delete.configure(state="disabled")
        self.btn_scan.configure(state="disabled")
        self.lbl_status.configure(text="Eliminando duplicados...")
        
        threading.Thread(target=self._run_deletion, daemon=True).start()
        
    def _run_deletion(self):
        deleted_count = 0
        for file_hash, paths in self.current_duplicates.items():
            # Dejar el primero, borrar el resto
            for path in paths[1:]:
                try:
                    os.remove(path)
                    deleted_count += 1
                except Exception as e:
                    pass
                    
        self.after(0, lambda: self.lbl_status.configure(text=f"Eliminación completa. Se borraron {deleted_count} archivos."))
        self.after(0, lambda: self.btn_scan.configure(state="normal"))
        self.current_duplicates = {}
