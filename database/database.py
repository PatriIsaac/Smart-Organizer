import sqlite3
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

class Database:
    def __init__(self, db_path: str = "database/smart_organizer.db"):
        self.db_path = db_path
        self._ensure_db_directory()
        self._initialize_tables()

    def _ensure_db_directory(self) -> None:
        """Asegura que el directorio de la base de datos exista."""
        path = Path(self.db_path)
        if not path.parent.exists():
            path.parent.mkdir(parents=True, exist_ok=True)

    def _get_connection(self) -> sqlite3.Connection:
        """Obtiene una conexión a la base de datos."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _initialize_tables(self) -> None:
        """Crea las tablas necesarias si no existen."""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                
                # Tabla de historial de operaciones
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS history (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                        filename TEXT NOT NULL,
                        source_path TEXT NOT NULL,
                        destination_path TEXT NOT NULL,
                        operation_type TEXT NOT NULL,
                        status TEXT NOT NULL
                    )
                ''')
                
                # Tabla de reglas personalizadas
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS rules (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        name TEXT NOT NULL,
                        conditions TEXT NOT NULL,
                        action TEXT NOT NULL,
                        target_directory TEXT,
                        is_active BOOLEAN DEFAULT 1
                    )
                ''')
                
                conn.commit()
                logger.info("Base de datos inicializada correctamente.")
        except sqlite3.Error as e:
            logger.error(f"Error inicializando la base de datos: {e}")

    def log_operation(self, filename: str, source: str, destination: str, op_type: str, status: str = "SUCCESS") -> None:
        """Registra una operación en el historial."""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO history (filename, source_path, destination_path, operation_type, status)
                    VALUES (?, ?, ?, ?, ?)
                ''', (filename, source, destination, op_type, status))
                conn.commit()
        except sqlite3.Error as e:
            logger.error(f"Error registrando operación en base de datos: {e}")

    def get_history(self, limit: int = 50) -> list:
        """Obtiene las operaciones más recientes."""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT id, timestamp, filename, source_path, destination_path, operation_type, status 
                    FROM history 
                    ORDER BY id DESC LIMIT ?
                ''', (limit,))
                return [dict(row) for row in cursor.fetchall()]
        except sqlite3.Error as e:
            logger.error(f"Error leyendo historial: {e}")
            return []

    def get_operation(self, op_id: int) -> dict:
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('SELECT * FROM history WHERE id = ?', (op_id,))
                row = cursor.fetchone()
                return dict(row) if row else None
        except sqlite3.Error as e:
            logger.error(f"Error leyendo operación: {e}")
            return None

    def clear_history(self) -> bool:
        """Elimina todos los registros del historial."""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('DELETE FROM history')
                conn.commit()
                return True
        except sqlite3.Error as e:
            logger.error(f"Error limpiando historial: {e}")
            return False

    def get_rules(self) -> list:
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('SELECT * FROM rules')
                return [dict(row) for row in cursor.fetchall()]
        except sqlite3.Error as e:
            logger.error(f"Error leyendo reglas: {e}")
            return []

    def insert_rule(self, name: str, conditions: str, action: str, target: str) -> bool:
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO rules (name, conditions, action, target_directory)
                    VALUES (?, ?, ?, ?)
                ''', (name, conditions, action, target))
                conn.commit()
                return True
        except sqlite3.Error as e:
            logger.error(f"Error insertando regla: {e}")
            return False
            
    def delete_rule(self, rule_id: int) -> bool:
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('DELETE FROM rules WHERE id = ?', (rule_id,))
                conn.commit()
                return True
        except sqlite3.Error as e:
            logger.error(f"Error eliminando regla: {e}")
            return False

    def update_rule(self, rule_id: int, name: str, conditions: str, action: str, target: str) -> bool:
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    UPDATE rules 
                    SET name = ?, conditions = ?, action = ?, target_directory = ?
                    WHERE id = ?
                ''', (name, conditions, action, target, rule_id))
                conn.commit()
                return True
        except sqlite3.Error as e:
            logger.error(f"Error actualizando regla: {e}")
            return False
