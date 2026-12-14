# syntax=docker/dockerfile:1
ARG HOME_ASSISTANT_VERSION=2026.12.2
ARG ANDROIDTV_COMMIT=0b293ec20a53994b70ae4f80dff3ccf0635985d0

FROM alpine:3.22 AS source
ARG ANDROIDTV_COMMIT
RUN apk add --no-cache git ca-certificates
WORKDIR /src
RUN git init \
    && git remote add origin https://github.com/fwfurtado/python-androidtv.git \
    && git fetch --depth=1 origin "${ANDROIDTV_COMMIT}" \
    && git checkout --detach FETCH_HEAD \
    && test "$(git rev-parse HEAD)" = "${ANDROIDTV_COMMIT}" \
    && mkdir /out \
    && git archive HEAD | tar -x -C /out

FROM ghcr.io/home-assistant/home-assistant:${HOME_ASSISTANT_VERSION} AS runtime
ARG HOME_ASSISTANT_VERSION
ARG ANDROIDTV_COMMIT
# Replace only androidtv; keep all runtime dependencies pinned by Home Assistant.
RUN --mount=type=bind,from=source,source=/out,target=/tmp/androidtv-source,rw \
    uv pip install --system --reinstall --no-deps /tmp/androidtv-source \
    && python3 -c 'from importlib.metadata import version; from pathlib import Path; import androidtv.constants as c; assert version("androidtv") == "0.0.75+tido.7"; assert version("adb-shell") == "0.4.4"; assert Path(c.__file__).read_bytes() == Path("/tmp/androidtv-source/androidtv/constants.py").read_bytes()'
LABEL org.opencontainers.image.title="home-assistant" \
      org.opencontainers.image.authors="The Lab Zone; Home Assistant and python-androidtv contributors" \
      org.opencontainers.image.vendor="The Lab Zone" \
      org.opencontainers.image.licenses="Apache-2.0 AND MIT" \
      org.opencontainers.image.base.name="ghcr.io/home-assistant/home-assistant:${HOME_ASSISTANT_VERSION}" \
      io.the-lab-zone.androidtv.revision="${ANDROIDTV_COMMIT}"
# Preserve the official image's entrypoint, command, user, and configuration path.
