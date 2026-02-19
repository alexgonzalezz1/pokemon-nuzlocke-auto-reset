# ============================================================================
# Dockerfile - Pokémon Nuzlocke Auto-Reset
# Optimizado para PCs con poca RAM (2-4GB)
# ============================================================================

FROM python:3.10-slim

# Variables de entorno para optimización
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    DEBIAN_FRONTEND=noninteractive \
    # Limitar memoria de Python
    MALLOC_ARENA_MAX=2

# Instalar dependencias del sistema (mínimas)
RUN apt-get update && apt-get install -y --no-install-recommends \
    # Tesseract OCR
    tesseract-ocr \
    tesseract-ocr-spa \
    # Librerías para OpenCV y captura de pantalla
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgomp1 \
    libgl1-mesa-glx \
    # X11 forwarding para captura de pantalla en Docker
    x11-apps \
    xvfb \
    # Herramientas
    curl \
    && rm -rf /var/lib/apt/lists/*

# Crear directorio de trabajo
WORKDIR /app

# Copiar requirements primero (cache layer)
COPY requirements.txt .

# Instalar dependencias Python (sin cache para ahorrar espacio)
RUN pip install --no-cache-dir -r requirements.txt

# Instalar Ollama (para LLM local)
RUN curl -fsSL https://ollama.ai/install.sh | sh

# Copiar código de la aplicación
COPY *.py .
COPY config.json .

# Crear carpeta para capturas
RUN mkdir -p /app/capturas

# Script de inicio que descarga el modelo LLM si no existe
COPY docker-entrypoint.sh /usr/local/bin/
RUN chmod +x /usr/local/bin/docker-entrypoint.sh

# Exponer puerto para Ollama (opcional, para monitoreo)
EXPOSE 11434

ENTRYPOINT ["docker-entrypoint.sh"]
CMD ["python", "main.py"]
