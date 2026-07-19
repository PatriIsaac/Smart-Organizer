from pathlib import Path
from core.rules import RuleEngine
from typing import List, Dict

class PreviewEngine:
    def __init__(self, rule_engine: RuleEngine):
        self.rule_engine = rule_engine
        
    def generate_preview(self, directory_path: str, recursive: bool = True, in_place: bool = False) -> List[Dict[str, str]]:
        """
        Analiza un directorio y genera una lista de los cambios propuestos
        sin realizar ninguna modificación real en los archivos.
        """
        path = Path(directory_path)
        preview_list = []
        
        if not path.exists() or not path.is_dir():
            return preview_list
            
        iterator = path.rglob("*") if recursive else path.glob("*")
            
        for file_path in iterator:
            if file_path.is_file():
                rule = self.rule_engine.evaluate_file(file_path)
                
                if rule:
                    if in_place:
                        # Extraemos solo el nombre de la carpeta destino de la regla 
                        # y lo anexamos a la ruta seleccionada originalmente
                        folder_name = Path(rule.target_directory).name
                        target_dir = path / folder_name
                    else:
                        target_dir = Path(rule.target_directory)
                        
                    target_path = target_dir / file_path.name
                    
                    preview_list.append({
                        "filename": file_path.name,
                        "source": str(file_path),
                        "destination": str(target_path),
                        "action": rule.action,  # 'move', 'copy'
                        "rule_name": rule.name
                    })
                else:
                    # Archivo ignorado / sin regla aplicable
                    preview_list.append({
                        "filename": file_path.name,
                        "source": str(file_path),
                        "destination": "N/A",
                        "action": "skip",
                        "rule_name": "Ninguna"
                    })
                    
        return preview_list
