import shutil
import logging
from pathlib import Path
from core.organizer import FileOrganizer

logger = logging.getLogger(__name__)

class UndoEngine:
    def __init__(self, database):
        self.db = database
        self.organizer = FileOrganizer(database)
        
    def get_recent_operations(self, limit: int = 50):
        """Obtiene las operaciones recientes desde la base de datos."""
        return self.db.get_history(limit)
        
    def undo_operation(self, operation_id: int) -> bool:
        """
        Revierte una operación específica.
        Si fue MOVE: Mueve de destination_path a source_path
        Si fue COPY: Elimina destination_path
        """
        operation = self.db.get_operation(operation_id)
        
        if not operation:
            logger.error("Operación no encontrada para deshacer.")
            return False
            
        src = Path(operation['source_path'])
        dst = Path(operation['destination_path'])
        op_type = operation['operation_type']
        
        if not dst.exists():
            logger.warning(f"No se puede deshacer: El archivo destino ya no existe ({dst})")
            return False
            
        try:
            if op_type == "MOVE":
                # Mover de regreso usando shutil directamente para no generar un nuevo log
                import shutil
                shutil.move(str(dst), str(src))
                logger.info(f"Deshecho (Mover): {dst} -> {src}")
                
            elif op_type == "COPY":
                # Para deshacer COPY, borramos la copia
                dst.unlink()
                logger.info(f"Deshecho (Copiar): Eliminado {dst}")
                
            # Eliminar la operación del historial para que desaparezca de la tabla inmediatamente
            with self.db._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('DELETE FROM history WHERE id = ?', (operation_id,))
                conn.commit()
                
            return True
        except Exception as e:
            logger.error(f"Error deshaciendo operación {operation_id}: {e}")
            return False
