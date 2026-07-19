class StatisticsEngine:
    def __init__(self, database):
        self.db = database
        
    def get_dashboard_summary(self) -> dict:
        """
        Obtiene un resumen general para el Dashboard consultando la BD
        o calculando en tiempo real si es necesario.
        """
        # TODO: self.db.query("SELECT COUNT(*) FROM history")
        return {
            "total_operations": 0,
            "space_saved_mb": 0.0,
            "files_organized": 0,
            "recent_activity": []
        }
        
    def get_extension_distribution(self, scan_results: dict) -> dict:
        """
        A partir de los resultados de un escaneo (generados por FileScanner),
        prepara los datos para ser graficados (ej. matplotlib o gráficos de CustomTkinter).
        """
        if not scan_results or "extensions" not in scan_results:
            return {}
            
        # Ordenar por cantidad y tomar los top 10
        sorted_exts = sorted(scan_results["extensions"].items(), key=lambda x: x[1], reverse=True)
        return dict(sorted_exts[:10])
        
    def get_category_distribution(self, scan_results: dict) -> dict:
        """
        Prepara los datos de categorías para gráficos de pastel o barras.
        """
        if not scan_results or "categories" not in scan_results:
            return {}
            
        return scan_results["categories"]
