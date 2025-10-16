# syntax=docker/dockerfile:1.7
ARG PYTHON_VERSION=3.13

####################################
# Base (Debian slim)
####################################
FROM python:${PYTHON_VERSION}-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1 \
    DEBIAN_FRONTEND=noninteractive \
    CPLUS_INCLUDE_PATH=/usr/include/gdal \
    C_INCLUDE_PATH=/usr/include/gdal \
    GDAL_DATA=/usr/share/gdal

# User and basic dirs (no APP_HOME here)
ENV APP_USER=web
ENV HOME=/home/${APP_USER}
ENV APP_HOME=${HOME}/foodnomad
ENV PYTHONPATH=${APP_HOME}
# Use UID/GID from Host to allow write access in dev, when directly mounting folders.
# Use :ro in docker compose to limit permissions
ARG APP_UID=1000
ARG APP_GID=1000

RUN groupadd -g ${APP_GID} ${APP_USER} && \
    useradd -u ${APP_UID} -g ${APP_GID} -m -d ${HOME} -s /bin/bash ${APP_USER}

# Assign correct ownership to $APP_HOME
RUN install -d -o ${APP_USER} -g ${APP_USER} ${APP_HOME}

# System libs for Django + light GeoDjango (+ nc for waits)
# NOTE: libsqlite3-mod-spatialite provides the loadable module at /usr/lib/x86_64-linux-gnu/mod_spatialite.so
RUN apt-get update && apt-get install -y --no-install-recommends \
      ca-certificates curl \
      gdal-bin libgdal-dev \
      bash \
      libgeos-dev libproj-dev \
      libsqlite3-mod-spatialite sqlite3 \
      libpq5 \
      gettext \
      netcat-openbsd \
    && rm -rf /var/lib/apt/lists/*

# Ensure GDAL/GEOS libraries are discoverable for all Python invocations
# Create stable symlinks and set environment variables
RUN set -eux; \
    GDAL_SO="$(ls /usr/lib/*-linux-gnu/libgdal.so* 2>/dev/null | head -n1 || true)"; \
    GEOS_SO="$(ls /usr/lib/*-linux-gnu/libgeos_c.so* 2>/dev/null | head -n1 || true)"; \
    if [ -n "$GDAL_SO" ]; then ln -sf "$GDAL_SO" /usr/lib/libgdal.so; fi; \
    if [ -n "$GEOS_SO" ]; then ln -sf "$GEOS_SO" /usr/lib/libgeos_c.so; fi; \
    :

ENV GDAL_LIBRARY_PATH=/usr/lib/libgdal.so \
    GEOS_LIBRARY_PATH=/usr/lib/libgeos_c.so

# A neutral workdir; targets will override
WORKDIR ${APP_HOME}

USER root

####################################
# Builder: wheels + NLTK data
####################################
FROM base AS builder

RUN apt-get update && apt-get install -y --no-install-recommends \
      build-essential gcc g++ make \
      libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy only requirements first for cache efficiency
COPY requirements.txt /tmp/requirements.txt

# Build wheels for requirements *and all transitive deps*
RUN python -m pip install --upgrade pip wheel setuptools && \
    mkdir -p /wheels && \
    pip wheel -r /tmp/requirements.txt -w /wheels

# Cache NLTK data (so runtime doesn't need internet)
ENV NLTK_DATA=/root/nltk_data
RUN set -eux; \
    mkdir -p "$NLTK_DATA"; \
    python -m pip install --no-cache-dir nltk; \
    python - <<'PY'
import os, nltk
dl = os.environ.get("NLTK_DATA")
nltk.download('punkt', download_dir=dl)
try:
    nltk.download('punkt_tab', download_dir=dl)
except Exception:
    pass
PY

####################################
# Runtime: install deps from wheels
####################################
FROM base AS runtime

USER root

# Wheels + requirements
COPY --from=builder /wheels /wheels
COPY --from=builder /tmp/requirements.txt /tmp/requirements.txt
RUN python -m pip install --no-index --find-links=/wheels -r /tmp/requirements.txt

# NLTK data
ENV NLTK_DATA=/usr/local/share/nltk_data
RUN mkdir -p ${NLTK_DATA}
COPY --from=builder /root/nltk_data ${NLTK_DATA}

# Shared entrypoint for all envs
COPY --chown=${APP_USER}:${APP_USER} entrypoint.sh /entrypoint.sh
RUN sed -i 's/\r$//g' /entrypoint.sh && chmod +x /entrypoint.sh

####################################
# Target: dev (bind-mount code)
####################################
FROM runtime AS dev

# Dev-only Node + Sass
RUN apt-get update && apt-get install -y --no-install-recommends nodejs npm \
  && npm install -g sass \
  && rm -rf /var/lib/apt/lists/*

# Dev mount point (no copy)
WORKDIR ${APP_HOME}
ENV APP_ENV=dev
ENV PYTHONPATH=${APP_HOME}

USER ${APP_USER}

#CMD ["/entrypoint.sh"]

####################################
# Target: test
####################################
FROM runtime AS test

# App home only for test/prod
USER ${APP_USER}
RUN mkdir -p ${APP_HOME}/staticfiles ${APP_HOME}/media ${APP_HOME}/backup
WORKDIR ${APP_HOME}
ENV APP_ENV=test

# Copy the whole repo for tests (adjust if needed)
COPY --chown=${APP_USER}:${APP_USER} web/ ${APP_HOME}/

# If you must bake ADC dev json (prefer mounting as secret)
COPY --chown=${APP_USER}:${APP_USER} food-nomad-adc-dev.json ${APP_HOME}/

USER ${APP_USER}

#CMD ["/entrypoint.sh"]

####################################
# Target: prod
####################################
FROM runtime AS prod

USER ${APP_USER}

RUN mkdir -p ${APP_HOME}/staticfiles ${APP_HOME}/media ${APP_HOME}/backup
WORKDIR ${APP_HOME}
ENV PP_ENV=prod

# Copy only what's needed (adjust paths to your repo)
COPY --chown=${APP_USER}:${APP_USER} web/ ${APP_HOME}/

# If you must bake ADC prod json (prefer mounting as secret)
COPY --chown=${APP_USER}:${APP_USER} food-nomad-adc-prod.json ${APP_HOME}/

# Set ownership of all directories to the web user
RUN chown -R ${APP_USER}:${APP_USER} $APP_HOME

USER ${APP_USER}

#CMD ["/entrypoint.sh"]
