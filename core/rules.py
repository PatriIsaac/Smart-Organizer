from dataclasses import dataclass
from typing import List, Callable
from pathlib import Path
from core.classifier import get_category_for_extension

@dataclass
class Rule:
    name: str
    condition_type: str # 'extension', 'category', 'size_greater_than'
    condition_value: str
    action: str # 'move', 'copy'
    target_directory: str
    is_active: bool = True
    contains_text: str = None

class RuleEngine:
    def __init__(self, database):
        self.db = database
        self.rules: List[Rule] = []
        self.load_rules()
        
    def load_rules(self):
        """Carga las reglas activas desde la base de datos."""
        self.rules = []
        db_rules = self.db.get_rules()
        
        # Ya no crearemos reglas por defecto. Solo las reglas personalizadas se usarán.
        for row in db_rules:
            # Parsear conditions: "tipo:valor|contains:texto"
            try:
                parts = row['conditions'].split("|")
                main_cond = parts[0]
                c_type, c_val = main_cond.split(":", 1)
                
                contains_val = None
                for p in parts[1:]:
                    if p.startswith("contains:"):
                        contains_val = p.split(":", 1)[1]
            except ValueError:
                continue
                
            # Asignamos el id de base de datos dinámicamente a la regla
            r = Rule(
                name=row['name'],
                condition_type=c_type,
                condition_value=c_val,
                action=row['action'],
                target_directory=row['target_directory'],
                is_active=bool(row['is_active']),
                contains_text=contains_val
            )
            r.id = row['id']
            self.rules.append(r)
            
        # Priorizar reglas específicas (las que tienen contains_text) sobre las generales
        self.rules.sort(key=lambda r: (0 if r.contains_text else 1, 0 if r.condition_type in ['extension', 'extensions'] else 1))
        
    def add_rule(self, name: str, condition_type: str, condition_value: str, action: str, target: str):
        """Añade una regla al motor y la guarda en BD."""
        conditions = f"{condition_type}:{condition_value}"
        success = self.db.insert_rule(name, conditions, action, target)
        if success:
            self.load_rules()
            return True
        return False
        
    def delete_rule(self, rule_id: int):
        success = self.db.delete_rule(rule_id)
        if success:
            self.load_rules()
            return True
        return False
        
    def update_rule(self, rule_id: int, name: str, condition_type: str, condition_value: str, action: str, target: str):
        conditions = f"{condition_type}:{condition_value}"
        success = self.db.update_rule(rule_id, name, conditions, action, target)
        if success:
            self.load_rules()
            return True
        return False
        
    def evaluate_file(self, file_path: Path) -> Rule | None:
        """
        Evalúa un archivo contra todas las reglas activas.
        Retorna la primera regla que coincida, o None.
        """
        if not file_path.is_file():
            return None
            
        ext = file_path.suffix.lower()
        cat = get_category_for_extension(ext)
        
        try:
            size_mb = file_path.stat().st_size / (1024 * 1024)
        except OSError:
            size_mb = 0

        for rule in self.rules:
            if not rule.is_active:
                continue
                
            if rule.contains_text and rule.contains_text.lower() not in file_path.name.lower():
                continue
                
            if rule.condition_type == 'extension' and rule.condition_value.lower() == ext:
                return rule
            elif rule.condition_type == 'extensions':
                exts = [e.strip().lower() for e in rule.condition_value.split(',')]
                clean_ext = ext.lstrip('.')
                if clean_ext in exts:
                    return rule
            elif rule.condition_type == 'category' and rule.condition_value.lower() == cat.lower():
                return rule
            elif rule.condition_type == 'size_greater_than' and size_mb > float(rule.condition_value):
                return rule
                
        return None
