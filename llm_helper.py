"""
LLM Helper - Corrección inteligente de nombres de Pokémon detectados por OCR.
Usa un modelo local ultra-ligero (TinyLlama 1.1B) para mejorar precisión sin overhead.

Funciona en modo OPCIONAL:
- Si Ollama no está instalado → usa solo OCR (backward compatible)
- Si el OCR tiene alta confianza → no consulta el LLM (rápido)
- Si el OCR es ambiguo → pregunta al LLM (inteligente)
"""

import os
import time
from typing import Optional, Tuple

# Intentar importar ollama (opcional)
try:
    import ollama
    OLLAMA_DISPONIBLE = True
except ImportError:
    OLLAMA_DISPONIBLE = False


class LLMHelper:
    """Asistente LLM para corregir y validar nombres de Pokémon."""

    def __init__(self, config: dict, habilitado: bool = True):
        self.config = config
        self.habilitado = habilitado and OLLAMA_DISPONIBLE
        self.modelo = "tinyllama:1.1b"  # 637MB - perfecto para PC viejos
        self.modelo_listo = False
        self.cache_respuestas = {}  # Cache para no preguntar lo mismo 2 veces
        
        if self.habilitado:
            self._verificar_ollama()
        else:
            if habilitado and not OLLAMA_DISPONIBLE:
                print("[INFO] LLM deshabilitado: ollama no instalado (pip install ollama)")

    def _verificar_ollama(self):
        """Verifica que Ollama esté corriendo y el modelo descargado."""
        try:
            # Verificar que el servicio Ollama esté corriendo
            modelos = ollama.list()
            modelos_nombres = [m['name'] for m in modelos.get('models', [])]
            
            if self.modelo in modelos_nombres or any(self.modelo.split(':')[0] in m for m in modelos_nombres):
                self.modelo_listo = True
                print(f"[INFO] LLM habilitado: {self.modelo} ✓")
            else:
                print(f"[INFO] Descargando modelo {self.modelo} (637MB, solo la primera vez)...")
                ollama.pull(self.modelo)
                self.modelo_listo = True
                print(f"[INFO] Modelo listo ✓")
                
        except Exception as e:
            print(f"[WARN] LLM no disponible: {e}")
            print("       Para habilitarlo: instala Ollama (https://ollama.ai)")
            self.habilitado = False

    def corregir_nombre(self, nombre_ocr: str, confianza_ocr: float, 
                       pokemon_deseados: list) -> Tuple[Optional[str], float]:
        """
        Corrige un nombre detectado por OCR usando el LLM.
        
        Args:
            nombre_ocr: Texto leído por el OCR (puede tener errores).
            confianza_ocr: Confianza del matching difuso (0.0-1.0).
            pokemon_deseados: Lista de Pokémon que estamos buscando.
            
        Returns:
            Tuple (nombre_corregido, confianza_llm)
            - Si el LLM está seguro: (nombre, 0.9-1.0)
            - Si no está seguro: (None, confianza_baja)
        """
        # Si el LLM no está disponible, devolver None (fallback a OCR puro)
        if not self.habilitado or not self.modelo_listo:
            return None, 0.0

        # Si el OCR ya tiene alta confianza, no gastar recursos en LLM
        if confianza_ocr >= 0.85:
            return None, 0.0

        # Si el nombre está vacío o muy corto, no tiene sentido preguntar
        if not nombre_ocr or len(nombre_ocr) < 3:
            return None, 0.0

        # Consultar cache
        cache_key = f"{nombre_ocr.lower()}_{','.join(sorted(pokemon_deseados[:5]))}"
        if cache_key in self.cache_respuestas:
            return self.cache_respuestas[cache_key]

        # Construir prompt optimizado
        # Limitamos a los 15 Pokémon más probables para no saturar el modelo tiny
        opciones = ', '.join(pokemon_deseados[:15])
        prompt = f"""El OCR leyó: "{nombre_ocr}"
Pokémon posibles: {opciones}

¿Qué Pokémon es? Responde SOLO el nombre exacto o "ninguno".
Respuesta:"""

        try:
            inicio = time.time()
            
            # Generar respuesta con timeout y parámetros optimizados para velocidad
            respuesta = ollama.generate(
                model=self.modelo,
                prompt=prompt,
                options={
                    'temperature': 0.1,      # Más determinista
                    'top_p': 0.9,
                    'top_k': 20,
                    'num_predict': 20,       # Máximo 20 tokens (solo necesitamos un nombre)
                    'stop': ['\n', '.', ','] # Detener en primera palabra
                }
            )
            
            duracion = time.time() - inicio
            texto_respuesta = respuesta['response'].strip().lower()
            
            # Extraer nombre limpio
            nombre_limpio = self._extraer_nombre(texto_respuesta)
            
            # Verificar que esté en la lista de Pokémon deseados
            if nombre_limpio and nombre_limpio in [p.lower() for p in pokemon_deseados]:
                confianza_llm = 0.92  # Alta confianza si el LLM respondió correctamente
                print(f"    🤖 LLM: '{nombre_ocr}' → '{nombre_limpio}' ({duracion:.1f}s)")
                resultado = (nombre_limpio, confianza_llm)
            else:
                # El LLM no reconoció ningún Pokémon válido
                resultado = (None, 0.0)
            
            # Cachear
            self.cache_respuestas[cache_key] = resultado
            return resultado
            
        except Exception as e:
            print(f"    [WARN] Error LLM: {e}")
            return None, 0.0

    def _extraer_nombre(self, texto: str) -> Optional[str]:
        """Extrae el nombre del Pokémon de la respuesta del LLM."""
        texto = texto.lower().strip()
        
        # Remover palabras comunes de relleno
        palabras_ignorar = {'es', 'el', 'la', 'un', 'una', 'pokemon', 'pokémon', 
                           'probablemente', 'posiblemente', 'creo', 'que', 'respuesta',
                           'ninguno', 'none', 'no', 'sé'}
        
        palabras = texto.split()
        for palabra in palabras:
            # Limpiar puntuación
            palabra_limpia = ''.join(c for c in palabra if c.isalnum() or c == '-')
            if palabra_limpia and palabra_limpia not in palabras_ignorar and len(palabra_limpia) > 2:
                return palabra_limpia
        
        return None

    def analizar_imagen_directamente(self, imagen_path: str, pokemon_deseados: list) -> Tuple[Optional[str], float]:
        """
        [FUTURO] Analiza la imagen directamente con un modelo multimodal (LLaVA).
        Por ahora no implementado - usamos solo corrección de texto OCR.
        
        Para PC viejos, LLaVA (4GB+) sería muy lento. Dejamos esto para una mejora futura.
        """
        return None, 0.0


# Singleton global (se inicializa en main.py)
_llm_instance: Optional[LLMHelper] = None


def inicializar_llm(config: dict, habilitado: bool = True) -> LLMHelper:
    """Inicializa el LLM helper (llamar una vez al inicio)."""
    global _llm_instance
    _llm_instance = LLMHelper(config, habilitado)
    return _llm_instance


def obtener_llm() -> Optional[LLMHelper]:
    """Obtiene la instancia global del LLM helper."""
    return _llm_instance
