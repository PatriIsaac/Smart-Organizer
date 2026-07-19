# Definición de categorías y extensiones asociadas

CATEGORIES = {
    "Imágenes": {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tiff", ".webp", ".svg", ".ico"},
    "Videos": {".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv", ".webm", ".m4v"},
    "Música": {".mp3", ".wav", ".aac", ".flac", ".ogg", ".wma", ".m4a"},
    "Documentos": {".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".txt", ".rtf", ".odt", ".csv"},
    "Comprimidos": {".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz"},
    "Ejecutables": {".exe", ".msi", ".bat", ".cmd", ".sh", ".apk", ".app"},
    "Código fuente": {".py", ".js", ".html", ".css", ".java", ".c", ".cpp", ".cs", ".php", ".ts", ".json", ".xml"},
    "Diseños": {".psd", ".ai", ".indd", ".fig", ".sketch"},
    "Archivos CAD": {".dwg", ".dxf", ".stl", ".obj", ".step", ".iges"},
}

def get_category_for_extension(extension: str) -> str:
    """
    Recibe una extensión de archivo (ej. '.jpg') y devuelve su categoría principal.
    Si no se encuentra, devuelve 'Otros'.
    """
    ext_lower = extension.lower()
    for category, extensions in CATEGORIES.items():
        if ext_lower in extensions:
            return category
    return "Otros"
