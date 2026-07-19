import hashlib
from pathlib import Path
from collections import defaultdict
import logging

logger = logging.getLogger(__name__)

class DuplicateFinder:
    def __init__(self):
        self._is_running = False
        
    def _get_file_hash(self, file_path: Path, chunk_size: int = 8192) -> str:
        """Calcula el hash SHA-256 de un archivo de forma eficiente."""
        hasher = hashlib.sha256()
        try:
            with open(file_path, 'rb') as f:
                while chunk := f.read(chunk_size):
                    hasher.update(chunk)
            return hasher.hexdigest()
        except OSError as e:
            logger.error(f"Error leyendo archivo {file_path} para hash: {e}")
            return ""

    def find_duplicates(self, directory_path: str, progress_callback=None) -> dict:
        """
        Busca archivos duplicados en un directorio.
        Retorna un diccionario: { "hash": [lista de rutas de archivos] }
        """
        self._is_running = True
        path = Path(directory_path)
        
        # Primero agrupamos por tamaño para no calcular hashes de archivos únicos
        # Esto optimiza drásticamente el rendimiento en miles de archivos.
        size_dict = defaultdict(list)
        
        files_scanned = 0
        for file_path in path.rglob("*"):
            if not self._is_running:
                break
                
            if file_path.is_file():
                try:
                    size = file_path.stat().st_size
                    size_dict[size].append(file_path)
                    files_scanned += 1
                    
                    if progress_callback and files_scanned % 100 == 0:
                        progress_callback({"status": "Analizando tamaños...", "scanned": files_scanned})
                except OSError:
                    pass

        # Ahora calculamos hash SOLO para archivos que tengan el mismo tamaño
        hash_dict = defaultdict(list)
        files_to_hash = sum(len(paths) for paths in size_dict.values() if len(paths) > 1)
        hashed_count = 0
        
        for size, paths in size_dict.items():
            if not self._is_running:
                break
                
            if len(paths) > 1:
                for file_path in paths:
                    file_hash = self._get_file_hash(file_path)
                    if file_hash:
                        hash_dict[file_hash].append(file_path)
                        hashed_count += 1
                        
                        if progress_callback and hashed_count % 10 == 0:
                            progress_callback({
                                "status": "Calculando huellas digitales (SHA-256)...", 
                                "hashed": hashed_count,
                                "total_to_hash": files_to_hash
                            })

        self._is_running = False
        
        # Filtramos para retornar solo los que realmente están duplicados (mismo hash > 1)
        duplicates = {h: paths for h, paths in hash_dict.items() if len(paths) > 1}
        return duplicates
        
    def stop(self):
        self._is_running = False
