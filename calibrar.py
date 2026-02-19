"""
🎮 Calibración - Pokémon Auto-Reset (Game.exe)
================================================
Usa este script para ajustar la zona de la pantalla donde aparece
el nombre del Pokémon enemigo en combate.

IMPORTANTE: Ejecuta esto mientras estás EN UN COMBATE con un Pokémon visible.
"""

import json
import sys
import os
import time
import pyautogui
import pygetwindow as gw
from PIL import Image, ImageDraw

try:
    import pytesseract
    TESSERACT_OK = True
except ImportError:
    TESSERACT_OK = False


def cargar_config():
    ruta = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")
    with open(ruta, 'r', encoding='utf-8') as f:
        return json.load(f)


def main():
    print("=" * 60)
    print("🎮 CALIBRACIÓN - Pokémon Auto-Reset (Game.exe)")
    print("=" * 60)
    print()
    print("⚠️  Asegúrate de estar EN UN COMBATE con el Pokémon visible")
    print()

    config = cargar_config()
    titulo = config["juego"]["titulo_ventana"]

    # Buscar ventana
    print(f"🔍 Buscando ventana: '{titulo}'...")
    ventana = None
    for v in gw.getAllWindows():
        if titulo.lower() in v.title.lower() and v.title.strip():
            ventana = v
            break

    if not ventana:
        print(f"\n❌ No se encontró ventana con '{titulo}'.")
        print("\n   Ventanas disponibles:")
        for v in gw.getAllWindows():
            if v.title.strip():
                print(f"     - {v.title}")
        sys.exit(1)

    print(f"✅ Ventana: '{ventana.title}'")
    print(f"   Pos: ({ventana.left}, {ventana.top}) | Tamaño: {ventana.width}x{ventana.height}")

    # Enfocar
    try:
        if ventana.isMinimized:
            ventana.restore()
        ventana.activate()
    except Exception:
        pass
    time.sleep(0.5)

    # Capturar
    region = (ventana.left, ventana.top, ventana.width, ventana.height)
    print(f"\n📸 Capturando pantalla...")
    screenshot = pyautogui.screenshot(region=region)

    os.makedirs("capturas", exist_ok=True)
    screenshot.save("capturas/calibracion.png")
    print(f"   → capturas/calibracion.png")

    # Marcar región OCR
    r = config["deteccion"]["region_nombre_pokemon"]
    rx, ry, rw, rh = r["x"], r["y"], r["width"], r["height"]

    img_marcada = screenshot.copy()
    draw = ImageDraw.Draw(img_marcada)
    # Rectángulo rojo = región OCR actual
    draw.rectangle([(rx, ry), (rx + rw, ry + rh)], outline="red", width=3)
    draw.text((rx + 5, ry - 12), "REGION OCR", fill="red")

    # Dibujar cuadrícula para ayudar a posicionar
    w, h = img_marcada.size
    for x in range(0, w, 50):
        draw.line([(x, 0), (x, h)], fill=(100, 100, 100, 80), width=1)
        draw.text((x + 2, 2), str(x), fill=(150, 150, 150))
    for y in range(0, h, 50):
        draw.line([(0, y), (w, y)], fill=(100, 100, 100, 80), width=1)
        draw.text((2, y + 2), str(y), fill=(150, 150, 150))

    img_marcada.save("capturas/calibracion_marcada.png")
    print(f"   → capturas/calibracion_marcada.png (con cuadrícula y región)")

    # Recortar zona nombre
    zona = screenshot.crop((rx, ry, rx + rw, ry + rh))
    zona.save("capturas/calibracion_zona_nombre.png")
    print(f"   → capturas/calibracion_zona_nombre.png")

    # Test OCR
    if TESSERACT_OK:
        print(f"\n🔤 Probando OCR...")
        from detector_pokemon import DetectorPokemon
        detector = DetectorPokemon(config)
        nombre = detector.leer_nombre_pokemon(screenshot)
        if nombre:
            print(f"   Texto leído: '{nombre}'")
            match, conf = detector.buscar_coincidencia(nombre)
            if match:
                print(f"   🎯 Match: {match} ({conf:.0%})")
            else:
                print(f"   ❌ No coincide con tu lista")
        else:
            print(f"   ❌ No se leyó texto. Ajusta la región.")
    else:
        print("\n⚠️  pytesseract no instalado, no se puede probar OCR")

    # Instrucciones
    print(f"\n{'='*60}")
    print("📝 CÓMO AJUSTAR:")
    print(f"{'='*60}")
    print()
    print("1. Abre 'capturas/calibracion_marcada.png'")
    print("2. La cuadrícula tiene números cada 50px para orientarte")
    print("3. El RECTÁNGULO ROJO es donde el script lee el nombre")
    print("4. Debe cubrir SOLO el nombre del Pokémon enemigo")
    print()
    print("   Si no es correcto, edita config.json:")
    print()
    print('   "region_nombre_pokemon": {')
    print(f'       "x": {rx},         ← izquierda del nombre')
    print(f'       "y": {ry},         ← arriba del nombre')
    print(f'       "width": {rw},     ← ancho')
    print(f'       "height": {rh}      ← alto')
    print('   }')
    print()
    print("5. Vuelve a ejecutar: python calibrar.py")
    print("6. Repite hasta que la zona sea correcta")
    print()


if __name__ == "__main__":
    main()
