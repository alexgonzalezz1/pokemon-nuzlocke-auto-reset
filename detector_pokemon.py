"""
Módulo de detección de Pokémon.
Captura la pantalla del juego y usa OCR para leer el nombre del Pokémon enemigo.
"""

import os
import time
from datetime import datetime
from typing import Optional, Tuple
from PIL import Image, ImageEnhance, ImageFilter, ImageStat, ImageOps
import pyautogui

try:
    import pytesseract
    TESSERACT_DISPONIBLE = True
except ImportError:
    TESSERACT_DISPONIBLE = False

try:
    from rapidfuzz import fuzz, process
    RAPIDFUZZ_DISPONIBLE = True
except ImportError:
    RAPIDFUZZ_DISPONIBLE = False

# Importar LLM helper (opcional)
try:
    from llm_helper import obtener_llm
    LLM_HELPER_DISPONIBLE = True
except ImportError:
    LLM_HELPER_DISPONIBLE = False
    def obtener_llm():
        return None


class DetectorPokemon:
    """Detecta el Pokémon que aparece en pantalla usando OCR."""

    def __init__(self, config: dict):
        self.config = config
        self.deteccion_cfg = config["deteccion"]
        self.auto_cfg = config["automatizacion"]
        self.pokemon_deseados = [
            p.lower().strip()
            for p in config["pokemon_deseados"]["lista"]
        ]
        self.carpeta_capturas = self.auto_cfg.get("carpeta_capturas", "./capturas")
        # Resolver ruta relativa respecto al directorio del script, no al cwd
        if not os.path.isabs(self.carpeta_capturas):
            script_dir = os.path.dirname(os.path.abspath(__file__))
            self.carpeta_capturas = os.path.join(script_dir, self.carpeta_capturas)
        self.umbral_confianza = self.deteccion_cfg.get("umbral_confianza_ocr", 0.6)

        if self.auto_cfg.get("guardar_capturas_pantalla", True):
            os.makedirs(self.carpeta_capturas, exist_ok=True)

        if not TESSERACT_DISPONIBLE:
            print("[WARN] pytesseract no está instalado.")
            print("       pip install pytesseract")
            print("       + instalar Tesseract-OCR: https://github.com/UB-Mannheim/tesseract/wiki")

    def capturar_pantalla(self, region_ventana: Optional[tuple] = None) -> Optional[Image.Image]:
        """Captura la pantalla del juego con reintentos."""
        max_reintentos = 3
        for intento in range(max_reintentos):
            try:
                if region_ventana:
                    x, y, w, h = region_ventana
                    # Validar que la región tenga sentido
                    if w <= 0 or h <= 0:
                        print(f"  [WARN] Región de captura inválida: {region_ventana}")
                        return pyautogui.screenshot()  # Captura de toda la pantalla como fallback
                    return pyautogui.screenshot(region=(x, y, w, h))
                return pyautogui.screenshot()
            except Exception as e:
                if intento < max_reintentos - 1:
                    time.sleep(0.5)
                else:
                    print(f"  [ERROR] Captura falló tras {max_reintentos} intentos: {e}")
                    return None

    def preprocesar_para_ocr(self, imagen: Image.Image,
                              region_nombre: Optional[dict] = None) -> Image.Image:
        """
        Preprocesa la imagen para mejorar la lectura OCR.
        Optimizado para fuentes pixeladas de RPG Maker / Pokémon Essentials (Añil).
        """
        # Recortar zona del nombre del Pokémon
        if region_nombre:
            img_w, img_h = imagen.size
            x = max(0, region_nombre["x"])
            y = max(0, region_nombre["y"])
            w = region_nombre["width"]
            h = region_nombre["height"]
            # Asegurar que no exceda los límites de la imagen
            x2 = min(x + w, img_w)
            y2 = min(y + h, img_h)
            if x2 <= x or y2 <= y:
                print(f"  [WARN] Región OCR ({x},{y},{w},{h}) fuera de imagen ({img_w}x{img_h}). Usa 'python calibrar.py'.")
                # Usar imagen completa como fallback
            else:
                imagen = imagen.crop((x, y, x2, y2))

        # Escalar x4 con NEAREST para preservar píxeles de fuentes bitmap
        # (LANCZOS difumina los píxeles, NEAREST los mantiene nítidos)
        ancho, alto = imagen.size
        imagen = imagen.resize((ancho * 4, alto * 4), Image.NEAREST)

        # Escala de grises
        imagen = imagen.convert('L')

        # Aumentar contraste agresivamente (la fuente de Añil suele ser blanca/clara sobre fondo oscuro)
        imagen = ImageEnhance.Contrast(imagen).enhance(3.0)

        # Aumentar brillo para que el texto claro destaque
        imagen = ImageEnhance.Brightness(imagen).enhance(1.3)

        # Binarizar con umbral adaptativo
        # En Añil el texto suele ser blanco/amarillo sobre fondo de la barra de vida
        umbral = 140
        imagen = imagen.point(lambda p: 255 if p > umbral else 0)

        # Invertir si el texto es claro sobre fondo oscuro (como en Añil)
        # Tesseract lee mejor texto oscuro sobre fondo claro
        stat = ImageStat.Stat(imagen)
        media = stat.mean[0]
        if media < 128:
            # Más píxeles oscuros que claros → el fondo es oscuro → invertir
            imagen = ImageOps.invert(imagen)

        return imagen

    def leer_nombre_pokemon(self, imagen: Image.Image) -> str:
        """Lee el nombre del Pokémon de la imagen con OCR."""
        if not TESSERACT_DISPONIBLE:
            return ""

        region_nombre = self.deteccion_cfg.get("region_nombre_pokemon")
        img_procesada = self.preprocesar_para_ocr(imagen, region_nombre)

        try:
            # PSM 7 = tratar como una línea de texto
            # Whitelist ampliado para español (nombres con tilde, ñ, etc.)
            config_tess = (
                '--psm 7 '
                '-c tessedit_char_whitelist='
                'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
                'áéíóúüñÁÉÍÓÚÜÑ'
                '-.\' 0123456789'
            )
            texto = pytesseract.image_to_string(img_procesada, config=config_tess)
            nombre = texto.strip().lower()
            nombre = nombre.replace('\n', '').replace('\r', '')
            # Limpiar: solo letras, tildes, guión, punto, espacio
            nombre = ''.join(c for c in nombre if c.isalpha() or c in '-. \'' or c in 'áéíóúüñ')
            return nombre.strip()
        except Exception as e:
            print(f"  [ERROR] OCR falló: {e}")
            return ""

    def buscar_coincidencia(self, nombre_detectado: str) -> Tuple[Optional[str], float]:
        """
        Busca si el nombre detectado coincide con algún Pokémon deseado.
        Usa matching difuso + LLM para tolerar errores de OCR.
        """
        if not nombre_detectado:
            return None, 0.0

        nombre = nombre_detectado.lower().strip()

        # Coincidencia exacta
        if nombre in self.pokemon_deseados:
            return nombre, 1.0

        # Matching difuso
        mejor_match = None
        mejor_confianza = 0.0

        if RAPIDFUZZ_DISPONIBLE and self.pokemon_deseados:
            resultado = process.extractOne(
                nombre, self.pokemon_deseados, scorer=fuzz.ratio
            )
            if resultado:
                nombre_match, score, _ = resultado
                mejor_confianza = score / 100.0
                if mejor_confianza >= self.umbral_confianza:
                    mejor_match = nombre_match

        # Si la confianza es baja o media, intentar con LLM
        llm = obtener_llm()
        if llm and mejor_confianza < 0.85:  # Solo si OCR no está muy seguro
            nombre_llm, confianza_llm = llm.corregir_nombre(
                nombre_detectado, mejor_confianza, self.pokemon_deseados
            )
            # Si el LLM tiene más confianza que el matching difuso, usarlo
            if nombre_llm and confianza_llm > mejor_confianza:
                return nombre_llm, confianza_llm

        # Devolver mejor resultado (OCR fuzzy o LLM)
        if mejor_match:
            return mejor_match, mejor_confianza

        # Fallback: contenido parcial
        for pokemon in self.pokemon_deseados:
            if pokemon in nombre or nombre in pokemon:
                return pokemon, 0.7

        return None, 0.0

    def detectar_pokemon(self, region_ventana: Optional[tuple] = None,
                          intento: int = 0) -> Tuple[Optional[str], Optional[str], float]:
        """
        Proceso completo: captura → OCR → matching.
        Returns: (nombre_raw, pokemon_match, confianza)
        """
        imagen = self.capturar_pantalla(region_ventana)
        if imagen is None:
            return None, None, 0.0

        # Guardar captura
        if self.auto_cfg.get("guardar_capturas_pantalla", True):
            try:
                os.makedirs(self.carpeta_capturas, exist_ok=True)
                ts = datetime.now().strftime("%Y%m%d_%H%M%S")
                ruta = os.path.join(self.carpeta_capturas, f"intento_{intento:04d}_{ts}.png")
                imagen.save(ruta)
            except Exception as e:
                print(f"  [WARN] No se pudo guardar captura: {e}")

        nombre_raw = self.leer_nombre_pokemon(imagen)
        pokemon_match, confianza = self.buscar_coincidencia(nombre_raw)

        return nombre_raw, pokemon_match, confianza

    def detectar_pantalla_batalla(self, region_ventana: Optional[tuple] = None) -> bool:
        """
        Detecta si estamos en una pantalla de batalla (heurística por brillo/colores).
        Útil para saber si el encuentro ya empezó.
        """
        imagen = self.capturar_pantalla(region_ventana)
        if imagen is None:
            return False

        stat = ImageStat.Stat(imagen)
        # En batalla suele haber un fondo con colores distintos al overworld
        # Esto es heurístico, ajustable
        return True  # Por ahora siempre asume que sí
