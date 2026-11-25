# Образ для запуска тестов без дисплея (headless) — CI и локальная проверка.
# Само приложение поставляется как Windows .exe (см. .github/workflows/ci.yml),
# в контейнере оно не запускается.

FROM ghcr.io/astral-sh/uv:python3.13-bookworm-slim

# Системные библиотеки, нужные Qt для offscreen-режима.
RUN apt-get update && apt-get install -y --no-install-recommends \
        libgl1 libegl1 libxkbcommon0 libdbus-1-3 \
    && rm -rf /var/lib/apt/lists/*

ENV QT_QPA_PLATFORM=offscreen

WORKDIR /app
COPY . .
RUN uv sync --frozen

CMD ["uv", "run", "pytest"]
