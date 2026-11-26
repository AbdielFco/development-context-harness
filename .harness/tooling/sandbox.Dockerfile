# Aislamiento para CLI y code mode: sin red, usuario sin privilegios, repo montado de solo lectura salvo /work.
FROM python:3.12-slim
RUN useradd -m -u 1000 agent && apt-get update && apt-get install -y --no-install-recommends ripgrep git \
    && rm -rf /var/lib/apt/lists/*
USER agent
WORKDIR /work
# docker run --rm --network none --read-only --tmpfs /tmp -v "$PWD":/work harness-sandbox <cmd>
ENTRYPOINT ["bash", "-lc"]
