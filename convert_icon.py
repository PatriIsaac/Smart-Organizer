from PIL import Image
import os

img_path = r"C:\Users\tck_j\.gemini\antigravity\brain\12964d05-2505-48f5-be71-795c7794b1de\smart_organizer_logo_1784454812812.png"
out_path = r"d:\Usuarios\tck_j\Documents\REPOSITORIOS_PROJECTS\Organizador\assets\icon.ico"

# Create assets folder if not exists
os.makedirs(os.path.dirname(out_path), exist_ok=True)

img = Image.open(img_path)
# Ensure square and correct formats for ICO
img.save(out_path, format='ICO', sizes=[(256, 256)])
print("Icon generated successfully!")
