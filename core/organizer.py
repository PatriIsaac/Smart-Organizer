import shutil
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

class FileOrganizer:
    def __init__(self, database):
        """Requiere la base de datos para registrar el historial de operaciones."""
        self.db = database
        
    def _ensure_dir(self, directory: Path):
        if not directory.exists():
            directory.mkdir(parents=True, exist_ok=True)
            logger.info(f"Directorio creado: {directory}")

    def safe_move(self, source: str, destination: str) -> bool:
        """
        Mueve un archivo de forma segura y registra en base de datos.
        """
        src = Path(source)
        dst = Path(destination)
        
        if not src.exists() or not src.is_file():
            logger.error(f"Error: El origen no es un archivo válido ({source})")
            return False
            
        self._ensure_dir(dst.parent)
        
        # Evitar sobreescribir si ya existe
        final_dst = dst
        counter = 1
        while final_dst.exists():
            final_dst = dst.parent / f"{dst.stem}_{counter}{dst.suffix}"
            counter += 1
            
        try:
            shutil.move(str(src), str(final_dst))
            self.db.log_operation(src.name, str(src), str(final_dst), "MOVE", "SUCCESS")
            return True
        except Exception as e:
            logger.error(f"Error moviendo {src} a {final_dst}: {e}")
            self.db.log_operation(src.name, str(src), str(final_dst), "MOVE", f"ERROR: {str(e)}")
            return False

    def safe_copy(self, source: str, destination: str) -> bool:
        """
        Copia un archivo de forma segura y registra en base de datos.
        """
        src = Path(source)
        dst = Path(destination)
        
        if not src.exists() or not src.is_file():
            logger.error(f"Error: El origen no es un archivo válido ({source})")
            return False
            
        self._ensure_dir(dst.parent)
        
        final_dst = dst
        counter = 1
        while final_dst.exists():
            final_dst = dst.parent / f"{dst.stem}_{counter}{dst.suffix}"
            counter += 1
            
        try:
            shutil.copy2(str(src), str(final_dst))
            self.db.log_operation(src.name, str(src), str(final_dst), "COPY", "SUCCESS")
            return True
        except Exception as e:
            logger.error(f"Error copiando {src} a {final_dst}: {e}")
            self.db.log_operation(src.name, str(src), str(final_dst), "COPY", f"ERROR: {str(e)}")
            return False
