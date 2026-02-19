#!/bin/bash
# =============================================================================
# Entrypoint para Docker - Pokémon Auto-Reset
# Inicializa Ollama y descarga el modelo TinyLlama si es necesario
# =============================================================================

set -e

echo "🚀 Iniciando Pokémon Auto-Reset..."

# Iniciar Ollama en background
echo "📦 Iniciando Ollama..."
ollama serve &
OLLAMA_PID=$!

# Esperar a que Ollama esté listo
echo "⏳ Esperando a que Ollama esté listo..."
sleep 5

# Descargar modelo si no existe (solo primera vez)
if ! ollama list | grep -q "tinyllama"; then
    echo "📥 Descargando TinyLlama (637MB, solo la primera vez)..."
    ollama pull tinyllama:1.1b
    echo "✅ Modelo descargado"
else
    echo "✅ TinyLlama ya está disponible"
fi

# Ejecutar comando principal (main.py)
echo "🎮 Ejecutando script..."
exec "$@"
