@echo off
REM ===========================================================================
REM Script de instalación para Windows - Pokémon Auto-Reset
REM ===========================================================================

echo ========================================
echo   Pokemon Nuzlocke Auto-Reset
echo   Instalacion para Windows
echo ========================================
echo.

REM Verificar Python
echo [1/6] Verificando Python...
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python no encontrado. Instalalo desde: https://www.python.org/downloads/
    pause
    exit /b 1
)
echo     OK - Python instalado

REM Verificar pip
echo [2/6] Verificando pip...
pip --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] pip no encontrado
    pause
    exit /b 1
)
echo     OK - pip instalado

REM Instalar dependencias Python
echo [3/6] Instalando dependencias Python...
pip install -r requirements.txt
if errorlevel 1 (
    echo [ERROR] Fallo al instalar dependencias
    pause
    exit /b 1
)
echo     OK - Dependencias instaladas

REM Verificar Tesseract OCR
echo [4/6] Verificando Tesseract OCR...
tesseract --version >nul 2>&1
if errorlevel 1 (
    echo [WARN] Tesseract no encontrado
    echo     Descargalo de: https://github.com/UB-Mannheim/tesseract/wiki
    echo     Luego anadelo al PATH de Windows
    echo.
    echo     Continuar sin Tesseract? El OCR no funcionara.
    pause
) else (
    echo     OK - Tesseract instalado
)

REM Verificar/Instalar Ollama (LLM)
echo [5/6] Verificando Ollama (LLM)...
ollama --version >nul 2>&1
if errorlevel 1 (
    echo [INFO] Ollama no encontrado. Es OPCIONAL pero mejora la precision.
    echo.
    echo Descargar Ollama? (637MB modelo + 200MB Ollama)
    echo   1. Si - descargar e instalar Ollama (recomendado)
    echo   2. No - saltar (el script funcionara sin LLM)
    echo.
    set /p opcion="Opcion (1/2): "
    
    if "%opcion%"=="1" (
        echo.
        echo Descargando instalador de Ollama...
        powershell -Command "Invoke-WebRequest -Uri 'https://ollama.ai/download/OllamaSetup.exe' -OutFile 'OllamaSetup.exe'"
        echo.
        echo Ejecuta OllamaSetup.exe y vuelve a ejecutar este script
        pause
        exit /b 0
    ) else (
        echo     SKIP - Ollama omitido (LLM deshabilitado)
    )
) else (
    echo     OK - Ollama instalado
    echo     Descargando modelo TinyLlama (637MB, solo primera vez)...
    ollama pull tinyllama:1.1b
    if errorlevel 1 (
        echo     [WARN] Fallo al descargar modelo. Puedes intentar manualmente:
        echo            ollama pull tinyllama:1.1b
    ) else (
        echo     OK - Modelo TinyLlama listo
    )
)

REM Configurar rutas en config.json
echo [6/6] Configurando rutas del juego...
echo.
echo IMPORTANTE: Edita config.json y cambia estas rutas:
echo   - ruta_ejecutable: Ruta a tu Game.exe de Pokemon Anil
echo   - titulo_ventana: Titulo exacto de la ventana del juego
echo   - carpeta_juego: Carpeta donde esta el Game.exe
echo.
echo Ejemplo:
echo   "ruta_ejecutable": "C:/Juegos/PokemonAnil/Game.exe"
echo   "titulo_ventana": "Pokemon Anil"
echo.

REM Finalizar
echo ========================================
echo   INSTALACION COMPLETADA
echo ========================================
echo.
echo Proximos pasos:
echo   1. Edita config.json con la ruta de tu juego
echo   2. Abre Pokemon Anil y guarda la partida surfeando
echo   3. Ejecuta: python main.py --test (para probar)
echo   4. Ejecuta: python main.py (para empezar)
echo.
pause
