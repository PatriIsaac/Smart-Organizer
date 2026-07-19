import customtkinter as ctk
import logging
from pathlib import Path
from database.database import Database
from core.scanner import FileScanner
from core.rules import RuleEngine
from core.preview import PreviewEngine
from core.organizer import FileOrganizer
from core.undo import UndoEngine
from core.duplicate_finder import DuplicateFinder
from core.watcher import FolderWatcher
from core.statistics import StatisticsEngine

# Vistas
from ui.dashboard import DashboardView
from ui.organizer import OrganizerView
from ui.history import HistoryView
from ui.settings import SettingsView
from ui.duplicate import DuplicateView

# Configurar logs
def setup_logging():
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[
            logging.FileHandler("logs/app.log", encoding='utf-8'),
            logging.StreamHandler()
        ]
    )

class SmartOrganizerApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        # Inicialización de servicios core
        self.db = Database()
        self.scanner = FileScanner()
        self.rule_engine = RuleEngine(self.db)
        self.preview_engine = PreviewEngine(self.rule_engine)
        self.organizer = FileOrganizer(self.db)
        self.undo_engine = UndoEngine(self.db)
        self.duplicate_finder = DuplicateFinder()
        self.statistics = StatisticsEngine(self.db)
        # self.watcher = FolderWatcher(...) # Requiere callback, se configura luego
        
        # Configuración de la ventana principal
        self.title("Smart Organizer")
        self.geometry("1100x700")
        self.minsize(800, 600)
        
        # Icono
        icon_path = Path("assets/icon.ico")
        if icon_path.exists():
            self.iconbitmap(str(icon_path))
            
        # Tema personalizado basado en la imagen de referencia
        ctk.set_appearance_mode("dark")
        
        theme_path = Path("assets/theme.json")
        if theme_path.exists():
            ctk.set_default_color_theme(str(theme_path))
        else:
            ctk.set_default_color_theme("blue")
        
        # Layout principal (1x2): Menú lateral y Área principal
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)
        
        self.frames = {}
        self.current_button = None
        
        self.setup_ui()
        
    def setup_ui(self):
        # Frame del Menú Lateral
        self.sidebar_frame = ctk.CTkFrame(self, width=220, corner_radius=0)
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew")
        self.sidebar_frame.grid_rowconfigure(8, weight=1) # Empuja el tema hacia abajo
        
        # Título de la app
        self.logo_label = ctk.CTkLabel(
            self.sidebar_frame, 
            text="Smart Organizer", 
            font=ctk.CTkFont(size=20, weight="bold")
        )
        self.logo_label.grid(row=0, column=0, padx=20, pady=(20, 30))
        
        # Diccionario de botones para fácil acceso
        self.nav_buttons = {}
        
        # Función helper para crear botones
        def create_nav_button(row, text, view_name):
            btn = ctk.CTkButton(
                self.sidebar_frame, 
                text=text,
                corner_radius=8,
                height=40,
                border_spacing=10,
                text_color=("gray10", "gray90"),
                hover_color=("gray70", "gray30"),
                fg_color="transparent",
                anchor="w",
                command=lambda: self.select_frame(view_name)
            )
            btn.grid(row=row, column=0, padx=20, pady=5, sticky="ew")
            self.nav_buttons[view_name] = btn
            return btn
            
        create_nav_button(1, "Dashboard", "DashboardView")
        create_nav_button(2, "Organizador", "OrganizerView")
        create_nav_button(3, "Duplicados", "DuplicateView")
        create_nav_button(4, "Historial", "HistoryView")
        create_nav_button(5, "Configuración", "SettingsView")
        
        # Selector de Tema
        self.appearance_mode_label = ctk.CTkLabel(self.sidebar_frame, text="Tema:", anchor="w")
        self.appearance_mode_label.grid(row=9, column=0, padx=20, pady=(10, 0))
        self.appearance_mode_optionemenu = ctk.CTkOptionMenu(
            self.sidebar_frame, 
            values=["Light", "Dark", "System"], 
            command=self.change_appearance_mode_event
        )
        self.appearance_mode_optionemenu.grid(row=10, column=0, padx=20, pady=(10, 20))
        self.appearance_mode_optionemenu.set("System")
        
        # Área Principal (Main Frame)
        self.main_frame = ctk.CTkFrame(self, corner_radius=15, fg_color="transparent")
        self.main_frame.grid(row=0, column=1, sticky="nsew", padx=20, pady=20)
        self.main_frame.grid_rowconfigure(0, weight=1)
        self.main_frame.grid_columnconfigure(0, weight=1)
        
        # Inicializar vistas pasándoles 'app_ref' para acceder a los motores
        for F in (DashboardView, OrganizerView, DuplicateView, HistoryView, SettingsView):
            view_name = F.__name__
            frame = F(master=self.main_frame, app_ref=self, fg_color="transparent")
            self.frames[view_name] = frame
            
        # Seleccionar Dashboard por defecto
        self.select_frame("DashboardView")

    def select_frame(self, view_name):
        # Actualizar colores de los botones
        for name, btn in self.nav_buttons.items():
            if name == view_name:
                btn.configure(fg_color="#9DFF00", text_color="#000000", hover_color="#B4FF33") # Activo
            else:
                btn.configure(fg_color="transparent", text_color="#A0AEC0", hover_color="#222634") # Inactivo
                
        # Ocultar todos los frames
        for frame in self.frames.values():
            frame.grid_forget()
            
        # Mostrar el seleccionado
        self.frames[view_name].grid(row=0, column=0, sticky="nsew")

    def change_appearance_mode_event(self, new_appearance_mode: str):
        ctk.set_appearance_mode(new_appearance_mode)

if __name__ == "__main__":
    setup_logging()
    logging.info("Iniciando Smart Organizer...")
    
    app = SmartOrganizerApp()
    app.mainloop()
    
    logging.info("Smart Organizer cerrado.")
