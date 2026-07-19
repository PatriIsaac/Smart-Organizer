import time
import logging
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from pathlib import Path

logger = logging.getLogger(__name__)

class SmartOrganizerHandler(FileSystemEventHandler):
    def __init__(self, callback):
        super().__init__()
        self.callback = callback

    def on_created(self, event):
        if not event.is_directory:
            logger.info(f"Nuevo archivo detectado: {event.src_path}")
            if self.callback:
                self.callback(Path(event.src_path))

class FolderWatcher:
    def __init__(self, new_file_callback):
        self.observer = Observer()
        self.handler = SmartOrganizerHandler(new_file_callback)
        self.watches = {}
        
    def add_folder(self, folder_path: str):
        """Añade una carpeta a la lista de vigilancia."""
        path = Path(folder_path)
        if path.exists() and path.is_dir() and str(path) not in self.watches:
            watch = self.observer.schedule(self.handler, str(path), recursive=False)
            self.watches[str(path)] = watch
            logger.info(f"Vigilando carpeta: {path}")
            
    def remove_folder(self, folder_path: str):
        """Deja de vigilar una carpeta."""
        if folder_path in self.watches:
            self.observer.unschedule(self.watches[folder_path])
            del self.watches[folder_path]
            logger.info(f"Se dejó de vigilar: {folder_path}")
            
    def start(self):
        """Inicia el hilo del observador."""
        if not self.observer.is_alive():
            self.observer.start()
            logger.info("Folder Watcher iniciado.")
            
    def stop(self):
        """Detiene el observador."""
        if self.observer.is_alive():
            self.observer.stop()
            self.observer.join()
            logger.info("Folder Watcher detenido.")
