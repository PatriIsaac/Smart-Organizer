import threading
from pathlib import Path
import logging
from collections import defaultdict
from core.classifier import get_category_for_extension

logger = logging.getLogger(__name__)

class FileScanner:
    def __init__(self):
        self._is_running = False
        self._thread = None
        
    def scan_directory(self, directory_path: str, progress_callback=None, completion_callback=None, recursive: bool = True):
        """
        Inicia el análisis de un directorio en un hilo separado para no bloquear la UI.
        """
        if self._is_running:
            logger.warning("El escáner ya está en ejecución.")
            return

        path = Path(directory_path)
        if not path.exists() or not path.is_dir():
            if completion_callback:
                completion_callback({"error": "El directorio no existe o no es válido."})
            return
            
        self._is_running = True
        self._thread = threading.Thread(
            target=self._scan_task, 
            args=(path, progress_callback, completion_callback, recursive),
            daemon=True
        )
        self._thread.start()
        
    def _scan_task(self, path: Path, progress_callback, completion_callback, recursive):
        try:
            stats = {
                "total_size": 0,
                "file_count": 0,
                "folder_count": 0,
                "extensions": defaultdict(int),
                "categories": defaultdict(int),
                "items": [],
                "base_path": str(path)
            }
            
            # Recorrer el directorio
            # Usar rglob para recursivo (incluye subcarpetas), o glob para no recursivo
            iterator = path.rglob("*") if recursive else path.glob("*")
            
            for file_path in iterator:
                if not self._is_running:
                    break # Abortado
                    
                if file_path.is_file():
                    stats["file_count"] += 1
                    try:
                        size = file_path.stat().st_size
                        stats["total_size"] += size
                    except OSError:
                        pass # Archivo inaccesible
                        
                    ext = file_path.suffix.lower()
                    if ext:
                        stats["extensions"][ext] += 1
                        
                    cat = get_category_for_extension(ext)
                    stats["categories"][cat] += 1
                    
                elif file_path.is_dir():
                    stats["folder_count"] += 1
                    
                if len(stats["items"]) < 5000:
                    stats["items"].append({
                        "path": str(file_path),
                        "is_dir": file_path.is_dir()
                    })
                    
                if progress_callback and stats["file_count"] % 100 == 0:
                    # Reportar progreso intermedio cada 100 archivos
                    progress_callback(stats)
            
            if completion_callback and self._is_running:
                completion_callback(stats)
                
        except Exception as e:
            logger.error(f"Error durante el escaneo: {e}")
            if completion_callback:
                completion_callback({"error": str(e)})
        finally:
            self._is_running = False

    def stop_scan(self):
        """Detiene un escaneo en curso."""
        self._is_running = False
