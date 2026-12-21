# Image de production SIE Learn (Render, runtime Docker). Python 3.11, PyTorch CPU uniquement.
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PORT=10000
# Un seul fil OpenMP / BLAS : pic mémoire mesuré 527 Mio au lieu de 572 Mio pendant un réentraînement
# (docs/RAPPORT_MEMOIRE_RENDER.md). Sans effet sur les résultats ; latences mesurées dans le même rapport.
ENV OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
WORKDIR /app

# PyTorch CPU (≈ 200 Mo au lieu de plusieurs Go avec CUDA) : tient dans les 512 Mo du plan gratuit.
# TORCH_INDEX_URL n'est à changer que pour une construction locale sans accès à download.pytorch.org
# (ex. --build-arg TORCH_INDEX_URL=https://pypi.org/simple : roue CUDA plus lourde, réservée aux vérifications).
ARG TORCH_INDEX_URL=https://download.pytorch.org/whl/cpu
RUN pip install torch --index-url ${TORCH_INDEX_URL}
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY app ./app
COPY static ./static
COPY data ./data
COPY scripts ./scripts

# Utilisateur sans privilèges ; le disque du conteneur est éphémère (tout l'état durable est dans Neon)
RUN useradd --create-home sie && mkdir -p warehouse && chown -R sie /app
USER sie

# Render fournit $PORT ; /health sert de health check
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT} --proxy-headers --forwarded-allow-ips='*'"]
