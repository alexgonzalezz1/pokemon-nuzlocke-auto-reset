"""
Módulo de control del juego (Game.exe).
Gestiona: enfocar ventana, enviar teclas, soft-reset (F12) o cerrar/abrir el .exe.
"""

import os
import time
import subprocess
import pyautogui
import pygetwindow as gw
import keyboard
import psutil
from typing import Optional


class JuegoController:
    """Controla la ventana del Game.exe: teclas, resets, abrir/cerrar."""

    def __init__(self, config: dict):
        self.config = config
        self.juego_cfg = config["juego"]
        self.teclas = config["teclas_juego"]
        self.reset_cfg = config["reset"]
        self.auto_cfg = config["automatizacion"]
        self.titulo_ventana = self.juego_cfg["titulo_ventana"]
        self.ruta_exe = self.juego_cfg["ruta_ejecutable"]
        self.carpeta_juego = self.juego_cfg.get("carpeta_juego", "")
        self.ventana: Optional[gw.Win32Window] = None
        self.proceso = None

    # ─── GESTIÓN DE VENTANA ───────────────────────────────────────────

    def buscar_ventana(self) -> bool:
        """Busca la ventana del juego por su título (coincidencia parcial)."""
        for v in gw.getAllWindows():
            if self.titulo_ventana.lower() in v.title.lower() and v.title.strip():
                self.ventana = v
                return True
        return False

    def enfocar_ventana(self) -> bool:
        """Enfoca la ventana del juego para que reciba las teclas."""
        if not self.ventana:
            if not self.buscar_ventana():
                print(f"  [ERROR] No se encontró la ventana: '{self.titulo_ventana}'")
                return False
        try:
            if self.ventana.isMinimized:
                self.ventana.restore()
            self.ventana.activate()
            time.sleep(0.3)
            return True
        except Exception as e:
            # La ventana puede haberse cerrado, intentar buscar de nuevo
            if self.buscar_ventana():
                try:
                    self.ventana.activate()
                    time.sleep(0.3)
                    return True
                except Exception:
                    pass
            print(f"  [ERROR] No se pudo enfocar la ventana: {e}")
            return False

    def obtener_region_ventana(self) -> Optional[tuple]:
        """Devuelve (x, y, ancho, alto) de la ventana del juego, validando coordenadas."""
        if not self.ventana:
            if not self.buscar_ventana():
                return None
        try:
            # Verificar que la ventana no esté minimizada
            if self.ventana.isMinimized:
                return None

            x, y = self.ventana.left, self.ventana.top
            w, h = self.ventana.width, self.ventana.height

            # Proteger contra coordenadas negativas (ventana parcialmente fuera de pantalla)
            if x < 0:
                w += x  # Reducir ancho
                x = 0
            if y < 0:
                h += y  # Reducir alto
                y = 0

            # Proteger contra tamaño inválido
            if w <= 0 or h <= 0:
                return None

            return (x, y, w, h)
        except Exception:
            return None

    def listar_ventanas_disponibles(self) -> list:
        """Lista todas las ventanas abiertas (para debug)."""
        return [v.title for v in gw.getAllWindows() if v.title.strip()]

    # ─── ENVÍO DE TECLAS ──────────────────────────────────────────────

    def pulsar_tecla(self, nombre_tecla: str, duracion: float = 0.0):
        """
        Pulsa una tecla del juego.
        nombre_tecla: nombre lógico (CONFIRMAR, UP, etc.) o tecla directa (z, x, up...).
        duracion: mantener pulsada X segundos (0 = pulsación rápida).
        """
        # Resolver nombre lógico → tecla real
        tecla_real = self.teclas.get(nombre_tecla, nombre_tecla)

        # Ignorar teclas vacías o campos de comentario
        if not tecla_real or tecla_real.startswith("comentario"):
            return

        try:
            if duracion > 0:
                keyboard.press(tecla_real)
                time.sleep(duracion)
                keyboard.release(tecla_real)
            else:
                keyboard.press_and_release(tecla_real)
        except ValueError as e:
            print(f"  [WARN] Tecla '{nombre_tecla}' ('{tecla_real}') no reconocida: {e}")
        except Exception as e:
            print(f"  [WARN] Error al pulsar tecla '{tecla_real}': {e}")

        time.sleep(self.auto_cfg["delay_entre_acciones_seg"])

    def pulsar_combinacion(self, combinacion: str):
        """Pulsa una combinación de teclas (ej: 'ctrl+r', 'f12')."""
        keyboard.press_and_release(combinacion)
        time.sleep(self.auto_cfg["delay_entre_acciones_seg"])

    # ─── RESET DEL JUEGO ─────────────────────────────────────────────

    def soft_reset(self):
        """
        Soft-reset con F12 (estándar en RPG Maker).
        No cierra el juego, solo lo reinicia a la pantalla de título.
        """
        tecla = self.reset_cfg.get("tecla_soft_reset", "f12")
        print("  🔄 Soft-reset (F12)...")

        if not self.enfocar_ventana():
            print("  [WARN] No se pudo enfocar la ventana antes del reset")
            return

        self.pulsar_combinacion(tecla)
        delay = self.reset_cfg.get("delay_arranque_seg", 5.0)
        time.sleep(delay)

        # Tras F12, la ventana puede tardar en volver. Reintentar buscarla.
        self.ventana = None  # Invalidar referencia vieja
        for _ in range(10):
            if self.buscar_ventana():
                break
            time.sleep(0.5)
        else:
            print("  [WARN] No se encontró la ventana tras soft-reset")

    def cerrar_juego(self):
        """Cierra el Game.exe (mata el proceso)."""
        print("  ❌ Cerrando juego...")
        nombre_exe = os.path.basename(self.ruta_exe).lower()

        # Intentar cerrar por proceso
        for proc in psutil.process_iter(['name', 'pid']):
            try:
                if proc.info['name'] and proc.info['name'].lower() == nombre_exe:
                    proc.kill()
                    proc.wait(timeout=5)
                    print(f"    Proceso {proc.info['name']} (PID {proc.info['pid']}) cerrado.")
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.TimeoutExpired):
                pass

        # Fallback: taskkill
        try:
            subprocess.run(
                ['taskkill', '/F', '/IM', nombre_exe],
                capture_output=True, timeout=5
            )
        except Exception:
            pass

        self.ventana = None
        time.sleep(1.0)

    def abrir_juego(self):
        """Abre el Game.exe."""
        print(f"  🎮 Abriendo juego: {self.ruta_exe}")

        if not os.path.exists(self.ruta_exe):
            print(f"  [ERROR] No se encontró el ejecutable: {self.ruta_exe}")
            return False

        # Lanzar desde la carpeta del juego (importante para que encuentre sus archivos)
        cwd = self.carpeta_juego if self.carpeta_juego and os.path.isdir(self.carpeta_juego) else os.path.dirname(self.ruta_exe)

        try:
            self.proceso = subprocess.Popen(
                [self.ruta_exe],
                cwd=cwd,
                creationflags=subprocess.DETACHED_PROCESS
            )
            print(f"    PID: {self.proceso.pid}")
        except Exception as e:
            print(f"  [ERROR] No se pudo abrir el juego: {e}")
            return False

        # Esperar a que arranque
        delay = self.reset_cfg.get("delay_arranque_seg", 5.0)
        print(f"    Esperando {delay}s a que arranque...")
        time.sleep(delay)

        # Buscar la ventana
        intentos_busqueda = 10
        for _ in range(intentos_busqueda):
            if self.buscar_ventana():
                print(f"    ✅ Ventana encontrada: '{self.ventana.title}'")
                return True
            time.sleep(1)

        print(f"  [WARN] No se encontró la ventana tras abrir. Verifica titulo_ventana en config.json.")
        return False

    def reset_juego(self):
        """
        Resetea el juego según el método configurado.
        Después ejecuta la secuencia para cargar la partida guardada.
        """
        metodo = self.reset_cfg.get("metodo", "soft_reset")

        if metodo == "soft_reset":
            self.soft_reset()
        elif metodo == "cerrar_y_abrir":
            self.cerrar_juego()
            self.abrir_juego()
        else:
            print(f"  [ERROR] Método de reset desconocido: {metodo}")
            return

        # Ejecutar secuencia para cargar la partida
        print("  📂 Cargando partida guardada...")
        self.enfocar_ventana()
        secuencia_carga = self.reset_cfg.get("secuencia_cargar_partida", [])
        self._ejecutar_pasos(secuencia_carga)

    # ─── SECUENCIA DE ACCIONES ────────────────────────────────────────

    def _ejecutar_pasos(self, pasos: list):
        """Ejecuta una lista de pasos simples (tecla, esperar)."""
        for paso in pasos:
            accion = paso["accion"]
            desc = paso.get("descripcion", "")

            if accion == "esperar":
                time.sleep(paso.get("segundos", 1.0))

            elif accion == "tecla":
                tecla = paso.get("tecla", "CONFIRMAR")
                duracion = paso.get("duracion", 0.0)
                self.pulsar_tecla(tecla, duracion)

            elif accion == "combinacion":
                self.pulsar_combinacion(paso.get("combinacion", ""))

    def ejecutar_secuencia_encuentro(self, callback_captura=None) -> Optional[object]:
        """
        Ejecuta la secuencia para provocar un encuentro y capturar el resultado.
        
        Args:
            callback_captura: Función que se llama al paso 'captura_pantalla'.
        Returns:
            Resultado del callback_captura, o None.
        """
        secuencia = self.config["secuencia_encuentro"]["pasos"]
        resultado_captura = None

        for i, paso in enumerate(secuencia):
            accion = paso["accion"]
            desc = paso.get("descripcion", accion)
            print(f"    Paso {i+1}: {desc}")

            if accion == "esperar":
                time.sleep(paso.get("segundos", 1.0))

            elif accion == "tecla":
                tecla = paso.get("tecla", "CONFIRMAR")
                duracion = paso.get("duracion", 0.0)
                self.pulsar_tecla(tecla, duracion)

            elif accion == "esperar_encuentro":
                timeout = paso.get("timeout", 15)
                resultado_captura = self._caminar_hasta_encuentro(timeout, callback_captura)
                if resultado_captura:
                    # Si ya capturamos durante el encuentro, devolvemos
                    return resultado_captura

            elif accion == "captura_pantalla":
                if callback_captura:
                    resultado_captura = callback_captura()

        return resultado_captura

    def _caminar_hasta_encuentro(self, timeout: float, callback_captura=None):
        """
        Camina en dos direcciones alternas hasta que aparezca un encuentro.
        Lee las direcciones del config (por defecto LEFT/RIGHT para surf).
        Detecta el encuentro por cambio brusco de brillo (flash de batalla).
        """
        import pyautogui
        from PIL import ImageStat

        # Leer direcciones del config (surf = izquierda/derecha)
        sec_cfg = self.config.get("secuencia_encuentro", {})
        dir_ida = sec_cfg.get("direccion_ida", "LEFT")
        dir_vuelta = sec_cfg.get("direccion_vuelta", "RIGHT")

        inicio = time.time()
        pantalla_ref = None
        muestras_estabilizacion = 0  # Ignorar los primeros frames para estabilizar referencia
        FRAMES_ESTABILIZACION = 3   # Número de frames antes de empezar a detectar

        while time.time() - inicio < timeout:
            # Moverse en dirección de ida
            self.pulsar_tecla(dir_ida, 0.3)
            time.sleep(0.1)

            # Comprobar cambio de pantalla
            encontrado = self._comprobar_flash_batalla(pantalla_ref, muestras_estabilizacion, FRAMES_ESTABILIZACION)
            if encontrado is not None:
                if encontrado == True:
                    return None  # Encuentro detectado, el paso captura_pantalla lo maneja
                pantalla_ref = encontrado  # Actualizar referencia
            muestras_estabilizacion += 1

            # Moverse en dirección de vuelta
            self.pulsar_tecla(dir_vuelta, 0.3)
            time.sleep(0.1)

            # Comprobar otra vez
            encontrado = self._comprobar_flash_batalla(pantalla_ref, muestras_estabilizacion, FRAMES_ESTABILIZACION)
            if encontrado is not None:
                if encontrado == True:
                    return None
                pantalla_ref = encontrado
            muestras_estabilizacion += 1

        print(f"    ⚠️  Timeout: no se provocó encuentro en {timeout}s")
        return None

    def _comprobar_flash_batalla(self, pantalla_ref, muestras, min_muestras):
        """
        Comprueba si hubo un flash de batalla comparando el brillo de la pantalla.
        Returns:
            True si se detectó un encuentro.
            float (nuevo brillo ref) si no hubo encuentro.
            None si no se pudo capturar.
        """
        import pyautogui
        from PIL import ImageStat

        region = self.obtener_region_ventana()
        if not region:
            return None

        try:
            captura = pyautogui.screenshot(region=region)
            brillo = ImageStat.Stat(captura.convert('L')).mean[0]
        except Exception:
            return None

        if pantalla_ref is None or muestras < min_muestras:
            # Estabilizando referencia, no detectar aún
            return brillo

        diff = abs(brillo - pantalla_ref)
        if diff > 50:  # Flash de batalla
            print(f"    ⚔️  ¡Encuentro detectado! (cambio brillo: {diff:.0f})")
            time.sleep(3.5)
            return True

        # Media móvil para adaptar la referencia gradualmente
        return brillo * 0.3 + pantalla_ref * 0.7
