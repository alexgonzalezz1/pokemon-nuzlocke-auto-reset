@echo off
REM ===========================================================================
REM Script de instalación Docker para Windows - Pokémon Auto-Reset
REM ===========================================================================

echo ========================================
echo   Pokemon Nuzlocke Auto-Reset
echo   Instalacion Docker (Windows)
echo ========================================
echo.

REM Verificar Docker Desktop
echo [1/5] Verificando Docker Desktop...
docker --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Docker Desktop no encontrado
    echo.
    echo Descargalo de: https://www.docker.com/products/docker-desktop/
    echo.
    echo IMPORTANTE para PCs antiguos:
    echo   - Necesitas Windows 10 Pro/Enterprise o Windows 11
    echo   - Habilita virtualizacion en la BIOS
    echo   - Instala WSL2: wsl --install
    echo.
    pause
    exit /b 1
)
echo     OK - Docker instalado

REM Verificar Docker Compose
echo [2/5] Verificando Docker Compose...
docker-compose --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] docker-compose no encontrado
    echo     Instala Docker Desktop que incluye Compose
    pause
    exit /b 1
)
echo     OK - Docker Compose instalado

REM Instalar VcXsrv (servidor X11 para Windows)
echo [3/5] Verificando VcXsrv (servidor X11)...
if not exist "C:\Program Files\VcXsrv\vcxsrv.exe" (
    echo [WARN] VcXsrv no encontrado. Es necesario para capturar pantalla.
    echo.
    echo Descargar VcXsrv?
    echo   1. Si - descargar e instalar
    echo   2. No - ya lo tengo instalado
    echo.
    set /p opcion="Opcion (1/2): "
    
    if "%opcion%"=="1" (
        echo.
        echo Descargando VcXsrv...
        powershell -Command "Invoke-WebRequest -Uri 'https://sourceforge.net/projects/vcxsrv/files/latest/download' -OutFile 'vcxsrv-installer.exe'"
        echo.
        echo Ejecuta vcxsrv-installer.exe y vuelve a ejecutar este script
        pause
        exit /b 0
    )
) else (
    echo     OK - VcXsrv instalado
)

REM Configurar rutas en config.json
echo [4/5] Configurando config.json...
if not exist config.json (
    echo [ERROR] config.json no encontrado
    pause
    exit /b 1
)
echo.
echo EDITA config.json y configura:
echo   - ruta_ejecutable: Ruta ABSOLUTA a Game.exe dentro del contenedor
echo   - titulo_ventana: Titulo exacto de la ventana
echo.
echo Ejemplo para Docker:
echo   "ruta_ejecutable": "/juego/Game.exe"
echo   "carpeta_juego": "/juego"
echo.
echo Luego monta la carpeta del juego en docker-compose.yml:
echo   volumes:
echo     - C:/Juegos/PokemonAnil:/juego
echo.

REM Construir imagen Docker
echo [5/5] Construyendo imagen Docker...
docker-compose build
if errorlevel 1 (
    echo [ERROR] Fallo al construir imagen
    pause
    exit /b 1
)
echo     OK - Imagen construida

REM Finalizar
echo.
echo ========================================
echo   INSTALACION DOCKER COMPLETADA
echo ========================================
echo.
echo Proximos pasos:
echo.
echo   1. INICIA VcXsrv (XLaunch):
echo      - Display number: 0
echo      - Start no client: SI
echo      - Disable access control: SI (importante!)
echo.
echo   2. EDITA docker-compose.yml:
echo      volumes:
echo        - C:/Ruta/A/Tu/PokemonAnil:/juego
echo.
echo   3. EDITA config.json:
echo      "ruta_ejecutable": "/juego/Game.exe"
echo      "carpeta_juego": "/juego"
echo.
echo   4. EJECUTA:
echo      docker-compose run --rm pokemon-reset python main.py --test
echo.
echo   5. SI FUNCIONA:
echo      docker-compose run --rm pokemon-reset python main.py
echo.
pause
