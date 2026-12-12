# MATIVEO public demo container (Hugging Face Docker Space; also runs anywhere Docker runs).
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
# Hugging Face Spaces run the container as user 1000.
RUN useradd -m -u 1000 user
USER user
ENV HOME=/home/user PATH=/home/user/.local/bin:$PATH
WORKDIR /home/user/app

# CPU-only PyTorch keeps the image small. Override for testing: --build-arg TORCH_INDEX=https://pypi.org/simple
ARG TORCH_INDEX=https://download.pytorch.org/whl/cpu
COPY --chown=user requirements/deploy.txt requirements-deploy.txt
RUN pip install --user torch==2.13.0 --index-url ${TORCH_INDEX} \
    && pip install --user -r requirements-deploy.txt

# Bake model weights into the image so visitors never wait for a download.
RUN python -c "from mace.calculators import mace_mp; mace_mp(model='small', device='cpu')" \
    && python -c "from chgnet.model.model import CHGNet; CHGNet.load()"

COPY --chown=user . .
RUN python deploy/make_engine_config.py --out /home/user/engine-config.json

ENV MATIVEO_PUBLIC=1 \
    MATIVEO_HOST=0.0.0.0 \
    MATIVEO_PORT=7860 \
    MATIVEO_ENGINE_CONFIG=/home/user/engine-config.json \
    MATIVEO_RUNS=/tmp/mativeo-runs
EXPOSE 7860
CMD ["python", "server.py"]
