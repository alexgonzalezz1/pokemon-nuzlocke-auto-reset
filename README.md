# Pokémon Nuzlocke Auto-Reset

Script automático para hacer soft-resets en Pokémon Añil 4.0 (o cualquier juego RPG Maker XP) hasta encontrar un Pokémon deseado mediante OCR.

## 🎯 Características

- **Detección automática** de Pokémon enemigos mediante OCR (Tesseract)
- **Reseteo automático** del juego (cierre y reapertura del proceso)
- **Mejora con LLM** (TinyLlama) para corregir errores de OCR
- **Modo surf optimizado** para encuentros legendarios
- **Dockerizado** para fácil portabilidad y uso en PCs antiguos
- **Estadísticas** de intentos y tasa de éxito

## 📋 Requisitos

### Opción 1: Instalación Local (Windows)

- **Sistema operativo**: Windows 10/11
- **Python**: 3.8 o superior
- **Tesseract OCR**: [Descargar aquí](https://github.com/UB-Mannheim/tesseract/wiki)
- **Ollama** (opcional): Para mejorar precisión OCR - [Descargar aquí](https://ollama.ai/download)
- **Pokémon Añil 4.0** u otro juego RPG Maker XP

### Opción 2: Instalación Docker (Recomendado para PCs antiguos)

- **Docker Desktop**: [Descargar aquí](https://www.docker.com/products/docker-desktop/)
- **WSL2**: `wsl --install` en PowerShell como administrador
- **VcXsrv**: Servidor X11 para Windows - [Descargar aquí](https://sourceforge.net/projects/vcxsrv/)
- **Recursos mínimos**: 2GB RAM, 2 CPU cores

## 🚀 Instalación Rápida

### Opción 1: Local

```batch
# Clonar repositorio
git clone <tu-repo>
cd ScriptAutomatizacionPokemon

# Ejecutar instalador
install.bat
```

El script instalará:
1. Dependencias Python (requirements.txt)
2. Verificará Tesseract OCR
3. Descargará Ollama y TinyLlama (opcional, 637MB)

### Opción 2: Docker

```batch
# Clonar repositorio
git clone <tu-repo>
cd ScriptAutomatizacionPokemon

# Ejecutar instalador Docker
install_docker.bat
```

El script:
1. Verificará Docker Desktop
2. Instalará VcXsrv (servidor X11)
3. Construirá la imagen Docker

## ⚙️ Configuración

### 1. Editar `config.json`

```json
{
  "ruta_ejecutable": "C:/Juegos/PokemonAnil/Game.exe",  // Ruta a tu Game.exe
  "titulo_ventana": "Pokemon Anil",                     // Título exacto de la ventana
  "carpeta_juego": "C:/Juegos/PokemonAnil",            // Carpeta del juego
  "metodo_reset": "cerrar_y_abrir",                    // No cambiar (F12 no funciona)
  "delay_entre_intentos": 8.0,                         // Ajustar según velocidad del PC
  "pokemon_deseados": [
    "Articuno", "Zapdos", "Moltres", "Mewtwo",        // Añade o quita Pokémon
    "Lugia", "Ho-Oh", "Raikou", "Entei", "Suicune"
  ]
}
```

**Para Docker**, además edita `docker-compose.yml`:

```yaml
volumes:
  - C:/Juegos/PokemonAnil:/juego  # Monta la carpeta del juego
  - ./config.json:/app/config.json
```

Y actualiza `config.json` con rutas del contenedor:

```json
{
  "ruta_ejecutable": "/juego/Game.exe",
  "carpeta_juego": "/juego"
}
```

### 2. Calibrar región OCR (opcional)

```batch
# Local
python calibrar.py

# Docker
docker-compose run --rm pokemon-reset python calibrar.py
```

Esto genera `calibracion_marcada.png` mostrando la región que se captura. Ajusta en `config.json`:

```json
{
  "region_nombre": {
    "x": 8,        // Coordenadas de la esquina superior izquierda
    "y": 36,       // donde aparece el nombre del Pokémon enemigo
    "ancho": 180,  // Ancho del texto
    "alto": 30     // Alto del texto
  }
}
```

### 3. Preparar la partida

1. Abre **Pokémon Añil 4.0**
2. Navega hasta una zona de surf donde aparezcan tus Pokémon deseados
3. **Guarda la partida** mientras surfeas (guardado instantáneo)
4. Cierra el juego

## 🎮 Uso

### Modo Test (recomendado primero)

Prueba que el OCR detecta correctamente:

```batch
# Local
python main.py --test

# Docker
docker-compose run --rm pokemon-reset python main.py --test
```

Esto hará **1 intento** y mostrará:
- Captura de pantalla de la región OCR
- Nombre detectado por OCR
- Nombre corregido por LLM (si está disponible)
- Coincidencia encontrada

### Modo Manual

Tú controlas el reseteo con Enter:

```batch
# Local
python main.py --manual

# Docker
docker-compose run --rm pokemon-reset python main.py --manual
```

### Modo Automático (recomendado)

El script resetea automáticamente hasta encontrar un Pokémon deseado:

```batch
# Local
python main.py

# Docker (con VcXsrv ejecutándose)
docker-compose run --rm pokemon-reset python main.py
```

**Para Docker**: Antes de ejecutar, inicia **XLaunch** (VcXsrv):
1. Display number: `0`
2. Start no client: ✅ SÍ
3. Disable access control: ✅ SÍ (importante)

El script:
1. Abre el juego automáticamente
2. Espera a que cargue la partida
3. Mueve al personaje hacia la IZQUIERDA (surf)
4. Detecta el encuentro por el flash de batalla
5. Captura y lee el nombre del Pokémon con OCR
6. Si no es deseado, cierra y reabre el juego (reseteo)
7. Repite hasta encontrar un Pokémon de la lista

Salida esperada:

```
=== POKEMON NUZLOCKE AUTO-RESET ===
Modo: Automático
Legendarios buscados: Articuno, Zapdos, Moltres, Mewtwo...

[INFO] Inicializando LLM (TinyLlama)...
[OK] LLM listo
[INFO] Intentando iniciar juego...

Intento #1
  - Esperando carga del juego...
  - Moviendo hacia la izquierda (surf)...
  - Detectado flash de batalla!
  - Capturando nombre del Pokémon...
  - OCR detectó: "T3ntacool" (confianza: 72%)
  - LLM corrigió a: "Tentacool"
  - ❌ NO ENCONTRADO - Tentacool no está en la lista

Intento #2
  - Cerrando juego...
  - Reabriendo juego...
  ...

Intento #47
  - OCR detectó: "4rticuno" (confianza: 68%)
  - LLM corrigió a: "Articuno"
  - ✅ ¡ENCONTRADO! - Articuno

Estadísticas:
  - Intentos totales: 47
  - Tiempo transcurrido: 8m 23s
  - Promedio por intento: 10.7s
```

## 🐳 Comandos Docker Útiles

```batch
# Ver logs en tiempo real
docker-compose logs -f pokemon-reset

# Detener todos los contenedores
docker-compose down

# Reconstruir imagen (después de cambios)
docker-compose build --no-cache

# Verificar recursos usados
docker stats

# Limpiar caché de Ollama (liberar espacio)
docker-compose run --rm pokemon-reset rm -rf /root/.ollama/models
```

## 🔧 Solución de Problemas

### Local

**Error: "Tesseract no encontrado"**
- Descarga [Tesseract](https://github.com/UB-Mannheim/tesseract/wiki)
- Añádelo al PATH de Windows: `C:\Program Files\Tesseract-OCR`

**Error: "No se encuentra la ventana del juego"**
- Verifica que `titulo_ventana` en `config.json` coincida **exactamente**
- Prueba con `python -c "import pygetwindow; print(pygetwindow.getAllTitles())"`

**El OCR no detecta bien los nombres**
- Ejecuta `python calibrar.py` para ajustar la región
- Aumenta el tamaño de la región en `config.json`
- Verifica que el juego esté en **pantalla completa** o **ventana fija**

**El LLM tarda mucho**
- Desactiva el LLM editando `detector_pokemon.py`:
  ```python
  # Cambia esta línea
  usar_llm = False  # Originalmente True
  ```

### Docker

**Error: "Cannot connect to X server"**
- Verifica que VcXsrv esté ejecutándose
- En XLaunch, asegúrate de marcar **"Disable access control"**
- Añade tu IP a las excepciones del firewall

**El contenedor no puede capturar pantalla**
- Verifica que `DISPLAY=host.docker.internal:0` en `docker-compose.yml`
- Prueba con `DISPLAY=<tu-IP-local>:0` en lugar de `host.docker.internal`

**Poco rendimiento / se congela**
- Reduce `delay_entre_intentos` en `config.json` a `5.0` o menos
- Aumenta recursos en `docker-compose.yml`:
  ```yaml
  deploy:
    resources:
      limits:
        memory: 3G    # Era 2G
        cpus: '3'     # Era 2
  ```

**El modelo TinyLlama no se descarga**
- Descárgalo manualmente dentro del contenedor:
  ```batch
  docker-compose run --rm pokemon-reset ollama pull tinyllama:1.1b
  ```

## 📊 Optimización para PCs Antiguos

El script está optimizado para funcionar en hardware limitado:

- **RAM mínima**: 2GB (1GB juego + 637MB LLM + 400MB sistema)
- **CPU**: 2 cores suficiente
- **Disco**: 1.5GB (Ollama 200MB + modelo 637MB + imagen 500MB)

### Consejos de rendimiento:

1. **Usa Docker**: Aisla recursos y evita conflictos
2. **Aumenta `delay_entre_intentos`**: Dale más tiempo al PC para procesar
3. **Desactiva el LLM**: Si la RAM es muy escasa, el OCR solo funciona bien
4. **Cierra programas**: Libera RAM para el script

## 📝 Estructura del Proyecto

```
ScriptAutomatizacionPokemon/
├── config.json              # Configuración principal
├── main.py                  # Punto de entrada
├── juego_controller.py      # Control del Game.exe
├── detector_pokemon.py      # OCR y detección
├── llm_helper.py           # Integración TinyLlama
├── calibrar.py             # Herramienta de calibración
├── requirements.txt        # Dependencias Python
├── Dockerfile              # Imagen Docker
├── docker-compose.yml      # Orquestación Docker
├── docker-entrypoint.sh    # Script de inicio Docker
├── install.bat             # Instalador Windows local
├── install_docker.bat      # Instalador Windows Docker
└── README.md               # Este archivo
```

## 🤝 Contribuciones

PRs bienvenidas para:
- Soporte de más juegos RPG Maker XP
- Mejoras en la precisión OCR
- Optimización de rendimiento
- Nuevos métodos de reseteo

## 📜 Licencia

MIT License - Úsalo libremente para tus Nuzlockes 🎮

## 🙏 Créditos

- **Pokémon Añil 4.0**: Juego fan-made
- **Tesseract OCR**: Motor de reconocimiento de texto
- **Ollama + TinyLlama**: LLM para corrección inteligente
- **Docker**: Contenedorización

---

**¡Buena suerte en tu Nuzlocke randomizado!** 🍀
| F12 no resetea | Cambia método a `cerrar_y_abrir` |
| No provoca encuentros | Ajusta la `secuencia_encuentro` (más pasos de caminar) |
| Teclas no funcionan | Verifica `teclas_juego` en config.json |

## 💡 Tips

- **Guarda junto a la hierba**: 1 paso = encuentro casi inmediato
- **Modo manual**: Si el OCR da problemas, usa `--manual`. Sigue siendo mucho más cómodo que resetear a mano
- **Pokémon deseados**: Pon TODOS los que te interesen, no solo legendarios. Así hay más probabilidad de que pare
- **Speed Up**: Si tu juego tiene tecla de velocidad, el script puede usarla
