FROM python:3.10-slim

# Evita que o Python gere arquivos .pyc e faz os prints saírem na hora
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PORT=8080

WORKDIR /app

# Instala dependências do sistema necessárias para pacotes geoespaciais
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Instala os requisitos Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN pip install -e .

# Copia todo o código do projeto
COPY . .

# Expõe a porta dinâmica do Cloud Run
EXPOSE 8080

# Inicia o Streamlit configurado para a porta da nuvem
CMD streamlit run src/gemeo_cafe/app/app_streamlit.py \
    --server.port=${PORT} \
    --server.address=0.0.0.0 \
    --server.enableCORS=false \
    --server.enableXsrfProtection=false