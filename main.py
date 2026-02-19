"""
🎮 Pokémon Nuzlocke Randomizer - Auto Soft-Reset (Game.exe)
============================================================
Automatiza resets en un Pokémon fan-game (.exe) hasta encontrar
el Pokémon que buscas en un Nuzlocke Randomizado.

Flujo:
1. Soft-reset del juego (F12) o cerrar/abrir el .exe
2. Navega menús para cargar partida guardada
3. Camina hacia la hierba → provoca encuentro
4. Lee el nombre del Pokémon con OCR
5. ¿Es el que buscas? → ¡Para y avisa! 🎉
6. ¿No? → Vuelve al paso 1

Uso:
    python main.py                      # Modo automático (OCR)
    python main.py --manual             # Modo manual (tú confirmas)
    python main.py --test               # Test de captura/OCR
    python main.py --pokemon mewtwo     # Buscar uno específico
"""

import json
import os
import sys
import time
import argparse
from datetime import datetime, timedelta

from colorama import init, Fore, Style

from juego_controller import JuegoController
from detector_pokemon import DetectorPokemon
from llm_helper import inicializar_llm

init()  # Colores en Windows

BANNER = f"""
{Fore.YELLOW}╔══════════════════════════════════════════════════════════════╗
║  🎮 Pokémon Nuzlocke Randomizer - Auto Soft-Reset          ║
║  ════════════════════════════════════════════════════════    ║
║  Para Game.exe (fan-games, RPG Maker, etc.)                 ║
╚══════════════════════════════════════════════════════════════╝{Style.RESET_ALL}
"""


def alerta_sonora():
    """Reproduce alerta sonora al encontrar el Pokémon."""
    try:
        import winsound
        notas = [(523, 150), (659, 150), (784, 150), (1047, 300), (784, 150), (1047, 500)]
        for freq, dur in notas:
            winsound.Beep(freq, dur)
            time.sleep(0.05)
    except ImportError:
        for _ in range(5):
            print('\a', end='', flush=True)
            time.sleep(0.3)


def cargar_config() -> dict:
    ruta = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")
    if not os.path.exists(ruta):
        print(f"{Fore.RED}❌ No se encontró config.json{Style.RESET_ALL}")
        sys.exit(1)
    with open(ruta, 'r', encoding='utf-8') as f:
        return json.load(f)


def mostrar_config(config: dict):
    print(f"\n{Fore.CYAN}📋 Configuración:{Style.RESET_ALL}")
    print(f"   Juego: {config['juego']['ruta_ejecutable']}")
    print(f"   Ventana: '{config['juego']['titulo_ventana']}'")
    print(f"   Reset: {config['reset']['metodo']}")

    pokemons = config['pokemon_deseados']['lista']
    print(f"\n{Fore.GREEN}🎯 Pokémon deseados ({len(pokemons)}):{Style.RESET_ALL}")
    cols = 4
    for i in range(0, len(pokemons), cols):
        fila = pokemons[i:i+cols]
        print("   " + "  ".join(f"{Fore.YELLOW}{p:15s}{Style.RESET_ALL}" for p in fila))


def mostrar_estadisticas(pokemon_vistos: dict):
    """Muestra estadísticas de Pokémon encontrados."""
    if not pokemon_vistos:
        return
    print(f"\n{Fore.CYAN}📊 Pokémon vistos durante la búsqueda:{Style.RESET_ALL}")
    for pkmn, count in sorted(pokemon_vistos.items(), key=lambda x: -x[1])[:20]:
        barra = "█" * min(count, 30)
        print(f"   {pkmn:20s} {count:3d}x {Fore.GREEN}{barra}{Style.RESET_ALL}")


# ─── MODO AUTOMÁTICO ──────────────────────────────────────────────────

def modo_automatico(juego: JuegoController, detector: DetectorPokemon, config: dict):
    print(f"\n{Fore.GREEN}🤖 MODO AUTOMÁTICO (OCR){Style.RESET_ALL}")
    print(f"   Pulsa {Fore.RED}Ctrl+C{Style.RESET_ALL} para parar.\n")

    max_intentos = config["automatizacion"]["max_intentos"]
    inicio = time.time()
    pokemon_vistos = {}
    intento = 0  # Definir fuera del loop para que exista en except

    try:
        for intento in range(1, max_intentos + 1):
            transcurrido = str(timedelta(seconds=int(time.time() - inicio)))
            print(f"\n{Fore.CYAN}━━━ Intento #{intento} ━━━ Tiempo: {transcurrido} ━━━{Style.RESET_ALL}")

            # 1. Reset del juego + cargar partida
            #    El primer intento NO resetea: el juego ya está abierto y cargado
            if intento > 1:
                juego.reset_juego()
            else:
                print("  ▶️  Primer intento: usando partida ya cargada (sin reset)")

            # 2. Enfocar ventana
            if not juego.enfocar_ventana():
                print(f"  {Fore.RED}No se encontró la ventana. Esperando...{Style.RESET_ALL}")
                time.sleep(3)
                # Si la ventana desapareció, intentar reabrir el juego
                if config["reset"]["metodo"] == "cerrar_y_abrir":
                    juego.abrir_juego()
                continue

            # 3. Ejecutar secuencia de encuentro + captura
            region = juego.obtener_region_ventana()
            if not region:
                print(f"  {Fore.RED}No se pudo obtener la región de la ventana.{Style.RESET_ALL}")
                time.sleep(2)
                continue

            # Bind explícito para evitar closure bugs en el loop
            # Además obtiene región fresca al momento de la captura (la ventana puede moverse)
            def hacer_callback(num_intento):
                def callback_captura():
                    region_actual = juego.obtener_region_ventana() or region
                    return detector.detectar_pokemon(region_actual, num_intento)
                return callback_captura

            resultado = juego.ejecutar_secuencia_encuentro(hacer_callback(intento))

            if resultado:
                nombre_raw, pokemon_match, confianza = resultado

                if nombre_raw:
                    pokemon_vistos[nombre_raw] = pokemon_vistos.get(nombre_raw, 0) + 1
                    print(f"  🔍 Detectado: '{Fore.WHITE}{nombre_raw}{Style.RESET_ALL}'", end="")
                else:
                    print(f"  🔍 No se pudo leer el nombre", end="")

                if pokemon_match:
                    # ¡¡¡ENCONTRADO!!!
                    duracion = str(timedelta(seconds=int(time.time() - inicio)))
                    print(f"\n\n{Fore.GREEN}{'='*60}")
                    print(f"  🎉🎉🎉 ¡¡¡POKÉMON ENCONTRADO!!!")
                    print(f"  ")
                    print(f"  ⭐ {pokemon_match.upper()}")
                    print(f"  📊 Confianza OCR: {confianza:.0%}")
                    print(f"  🔢 Intentos: {intento}")
                    print(f"  ⏱️  Tiempo: {duracion}")
                    print(f"{'='*60}{Style.RESET_ALL}\n")

                    if config["automatizacion"].get("sonido_al_encontrar", True):
                        alerta_sonora()

                    mostrar_estadisticas(pokemon_vistos)
                    return
                else:
                    print(f"  → No es el que buscamos.")
            else:
                print(f"  ⚠️  No se obtuvo resultado de detección")

    except KeyboardInterrupt:
        duracion = str(timedelta(seconds=int(time.time() - inicio)))
        print(f"\n\n{Fore.YELLOW}⏹️  Detenido. Intentos: {intento} | Tiempo: {duracion}{Style.RESET_ALL}")
        mostrar_estadisticas(pokemon_vistos)


# ─── MODO MANUAL ──────────────────────────────────────────────────────

def modo_manual(juego: JuegoController, config: dict):
    print(f"\n{Fore.MAGENTA}🕹️  MODO MANUAL{Style.RESET_ALL}")
    print("   El script resetea y provoca el encuentro automáticamente.")
    print(f"   Tú miras la pantalla y escribes '{Fore.GREEN}si{Style.RESET_ALL}' si es el Pokémon correcto.")
    print(f"   Enter o '{Fore.RED}no{Style.RESET_ALL}' para seguir. '{Fore.YELLOW}salir{Style.RESET_ALL}' para terminar.\n")

    max_intentos = config["automatizacion"]["max_intentos"]
    inicio = time.time()
    intento = 0

    try:
        for intento in range(1, max_intentos + 1):
            transcurrido = str(timedelta(seconds=int(time.time() - inicio)))
            print(f"\n{Fore.CYAN}━━━ Intento #{intento} ━━━ {transcurrido} ━━━{Style.RESET_ALL}")

            # Primer intento no resetea (el juego ya está cargado)
            if intento > 1:
                juego.reset_juego()
            else:
                print("  ▶️  Primer intento: usando partida ya cargada")
            juego.enfocar_ventana()

            # Provocar encuentro
            juego.ejecutar_secuencia_encuentro()

            # Preguntar al usuario
            respuesta = input(f"\n  {Fore.YELLOW}¿Es el Pokémon que buscas? (si/no/salir): {Style.RESET_ALL}").strip().lower()

            if respuesta in ('si', 'sí', 's', 'yes', 'y'):
                duracion = str(timedelta(seconds=int(time.time() - inicio)))
                print(f"\n{Fore.GREEN}{'='*60}")
                print(f"  🎉 ¡¡¡ENCONTRADO!!! en {intento} intentos ({duracion})")
                print(f"{'='*60}{Style.RESET_ALL}")
                alerta_sonora()
                return

            elif respuesta in ('salir', 'exit', 'q'):
                print(f"\n{Fore.YELLOW}👋 Saliendo... ({intento} intentos){Style.RESET_ALL}")
                return

    except KeyboardInterrupt:
        duracion = str(timedelta(seconds=int(time.time() - inicio)))
        print(f"\n{Fore.YELLOW}⏹️  Detenido. Intentos: {intento} | Tiempo: {duracion}{Style.RESET_ALL}")


# ─── MODO TEST ────────────────────────────────────────────────────────

def modo_test(juego: JuegoController, detector: DetectorPokemon, config: dict):
    print(f"\n{Fore.BLUE}🧪 MODO TEST{Style.RESET_ALL}")
    print("   Prueba captura + OCR sin hacer reset.")
    print("   Asegúrate de estar EN UN COMBATE con el Pokémon visible.\n")

    if not juego.enfocar_ventana():
        print(f"{Fore.RED}❌ No se encontró la ventana del juego.{Style.RESET_ALL}")
        return

    time.sleep(1)
    region = juego.obtener_region_ventana()
    print(f"   Región ventana: {region}")

    nombre_raw, pokemon_match, confianza = detector.detectar_pokemon(region, 0)

    print(f"\n   📸 Captura tomada")
    print(f"   🔤 Texto OCR: '{nombre_raw or '(nada)'}'")

    if pokemon_match:
        print(f"   {Fore.GREEN}🎯 Coincide con: {pokemon_match} ({confianza:.0%}){Style.RESET_ALL}")
    else:
        print(f"   {Fore.YELLOW}❌ No coincide con ningún Pokémon de tu lista{Style.RESET_ALL}")

    print(f"\n   Si no lee bien → ejecuta: python calibrar.py")


# ─── MAIN ─────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Pokémon Auto Soft-Reset para Game.exe")
    parser.add_argument('--manual', '-m', action='store_true', help='Modo manual')
    parser.add_argument('--test', '-t', action='store_true', help='Modo test')
    parser.add_argument('--pokemon', '-p', nargs='+', help='Pokémon específicos (ej: --pokemon mewtwo lugia)')
    args = parser.parse_args()

    print(BANNER)
    config = cargar_config()

    if args.pokemon:
        config['pokemon_deseados']['lista'] = [p.lower() for p in args.pokemon]
        print(f"{Fore.YELLOW}🔄 Buscando: {', '.join(args.pokemon)}{Style.RESET_ALL}")

    mostrar_config(config)

    # Inicializar módulos
    juego = JuegoController(config)
    detector = DetectorPokemon(config)
    
    # Inicializar LLM (opcional, solo si está disponible)
    try:
        llm = inicializar_llm(config, habilitado=True)
    except Exception as e:
        print(f"{Fore.YELLOW}[INFO] LLM no disponible: {e}{Style.RESET_ALL}")

    # Verificar ventana
    print(f"\n{Fore.CYAN}🔍 Buscando ventana del juego...{Style.RESET_ALL}")
    if juego.buscar_ventana():
        print(f"   {Fore.GREEN}✅ Encontrada: '{juego.ventana.title}'{Style.RESET_ALL}")
    else:
        print(f"   {Fore.RED}❌ No se encontró '{config['juego']['titulo_ventana']}'{Style.RESET_ALL}")
        print(f"\n   Ventanas abiertas:")
        for v in juego.listar_ventanas_disponibles():
            print(f"     - {v}")

        if not args.test:
            print(f"\n   {Fore.YELLOW}Abre el juego primero o ajusta 'titulo_ventana' en config.json{Style.RESET_ALL}")
            sys.exit(1)

    # Countdown
    print(f"\n{Fore.YELLOW}⏳ Empezando en 3 segundos... ¡no toques nada!{Style.RESET_ALL}")
    for i in range(3, 0, -1):
        print(f"   {i}...")
        time.sleep(1)

    if args.test:
        modo_test(juego, detector, config)
    elif args.manual:
        modo_manual(juego, config)
    else:
        modo_automatico(juego, detector, config)


if __name__ == "__main__":
    main()
