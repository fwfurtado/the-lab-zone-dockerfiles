# syntax=docker/dockerfile:1
FROM docker.io/andrius/asterisk:22.12.0_debian-trixie@sha256:6d9a0c85e62a5761e9b9ab2ed0ef46ec7f59a2bedb53b47c1ddde9231b079e20

# stage-runtime copies /var/lib/asterisk from the image into the Pod's writable emptyDir.
COPY --chown=1000:999 --chmod=0444 \
    ai-generated-music-on-hold.alaw \
    ai-generated-music-on-hold.ulaw \
    /var/lib/asterisk/moh/

# The upstream sample has no configured users; its presence triggers the
# deprecated users.conf warning when pbx_config loads.
RUN rm /etc/asterisk/users.conf

# Keep all bundled country profiles; change only the default tone zone.
RUN grep -q '^country=us' /etc/asterisk/indications.conf \
    && sed -i 's/^country=us/country=br/' /etc/asterisk/indications.conf

LABEL org.opencontainers.image.title="asterisk" \
      org.opencontainers.image.authors="The Lab Zone" \
      org.opencontainers.image.vendor="The Lab Zone" \
      org.opencontainers.image.licenses="LicenseRef-Proprietary-Audio" \
      org.opencontainers.image.base.name="docker.io/andrius/asterisk:22.12.0_debian-trixie"
