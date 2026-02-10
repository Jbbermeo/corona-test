# 1. Usamos una versión ligera de Python
FROM python:3.11-slim

# 2. Creamos una carpeta dentro del servidor
WORKDIR /app

# 3. Copiamos las librerías e instalamos (requirements.txt)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 4. Copiamos tu código (main.py)
COPY main.py .

# 5. Abrimos el puerto 8080 (obligatorio para Google)
EXPOSE 8080

# 6. Comando para iniciar la aplicación
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080"]
