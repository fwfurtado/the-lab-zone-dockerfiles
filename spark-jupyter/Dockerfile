# JupyterLab para queries ad-hoc no lakehouse (substitui o pod sleep + pyspark REPL).
# Herda toda a matriz de jars da spark-delta -- NÃO adicionar jars aqui; mudanças de
# classpath pertencem à imagem base.
#
# jupyterlab 4.6.1: requires_python >=3.10 -- compatível com o Python 3.10 da base
# (mesma restrição que pinou o numpy em 2.2.6; bump de Python destrava os dois).

# 0.1.1 = build com Spark 4.1.1 (fix Delta 4.2.0 x Spark 4.1.2+);
# ajustar se o semver do CI atribuir outra tag
FROM ghcr.io/fwfurtado/spark-delta:0.2.0 AS sqlglot-wheel
USER root
# Build native sqlglot extensions in a separate stage; no compiler in runtime.
RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential python3-dev \
    && rm -rf /var/lib/apt/lists/*
RUN python3 -m pip install --no-cache-dir --upgrade pip==25.3 setuptools==80.10.2
COPY build-constraints.txt /tmp/build-constraints.txt
RUN python3 -m pip wheel --no-cache-dir --no-deps \
    --build-constraint /tmp/build-constraints.txt \
    --wheel-dir /wheels sqlglotc==30.39.0

FROM ghcr.io/fwfurtado/spark-delta:0.2.0

LABEL org.opencontainers.image.title="spark-jupyter" \
      org.opencontainers.image.authors="Mimi <fwfurtado@gmail.com>" \
      org.opencontainers.image.vendor="The Lab Zone" \
      org.opencontainers.image.licenses="MIT"

USER root

# jupyterlab-sql-editor SEM o extra [all]: o extra instala pyspark do PyPI --
# um SEGUNDO Spark (jars proprios, versao divergente) dentro de uma imagem cujo
# Spark canonico e o /opt/spark. O pyspark dos notebooks vem do PYTHONPATH.
# O magic %%sparksql ainda exige load_ext no startup do IPython (fica no app).
RUN python3 -m pip install --no-cache-dir --upgrade pip==25.3 setuptools==80.10.2
COPY --from=sqlglot-wheel /wheels /tmp/wheels
COPY build-constraints.txt /tmp/build-constraints.txt
RUN python3 -m pip install --no-cache-dir \
    --build-constraint /tmp/build-constraints.txt \
    --find-links /tmp/wheels --only-binary=sqlglotc \
    jupyterlab==4.6.1 jupyterlab-sql-editor==1.10.0 sqlglot==30.39.0 sqlglotc==30.39.0 && \
    python3 -m pip check && \
    python3 -c 'import importlib.metadata as m; assert m.version("sqlglotc") == "30.39.0"; assert not any(d.metadata["Name"].lower() == "pyspark" for d in m.distributions())' && \
    rm -rf /tmp/wheels /tmp/build-constraints.txt && \
    mkdir -p /home/spark/notebooks && \
    chown -R spark:spark /home/spark

# uid 185 (spark) não tem home na imagem base; Jupyter exige um gravável
ENV HOME=/home/spark

USER spark
WORKDIR /home/spark/notebooks

# O launch (pyspark com PYSPARK_DRIVER_PYTHON=jupyter-lab) fica no Deployment,
# junto dos confs canônicos -- a imagem não assume contexto de cluster.
