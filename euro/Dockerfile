FROM mcr.microsoft.com/playwright/python:v1.66.1-noble@sha256:1d5f6a9023d01cfbde83df74ac04bd7993bdde2ca3533ae78d1d06db8a2bc9f2 AS browsers
FROM python:3.12-slim-bookworm@sha256:632b142d1919e68b62ff253ce73cec78dc0ea7ae7809f096f50e36311ac3d0b2 AS base
ENV PLAYWRIGHT_BROWSERS_PATH=/ms-playwright PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HOME=/tmp/marketplace
WORKDIR /app
RUN apt-get update -qq && apt-get install -y --no-install-recommends libatomic1 libstdc++6 xauth x11vnc socat tigervnc-tools \
    && pip install --no-cache-dir 'playwright==1.66.1' 'mcp==1.30.0' 'uvicorn==0.58.0' 'httpx==0.29.0' 'websockets==17.4' \
    && python -m playwright install-deps chromium && rm -rf /var/lib/apt/lists/*
COPY --from=browsers /ms-playwright/chromium-1260 /ms-playwright/chromium-1260
RUN ln -s /dev/null /app/server.log && mkdir /app/.browser-profile

FROM base AS marketplace
ENV PYTHONPATH=/app/src DISPLAY=:91 FB_HEADLESS=0 XDG_CACHE_HOME=/tmp/cache
# A private checkout can have mode 0600. The runtime user must read these root-owned files.
COPY --chmod=u=rwX,go=rX src/*.py src/
COPY --chmod=u=rwX,go=rX euro/serve.py euro/runner.py euro/test_*.py euro/LICENSE euro/start euro/
USER 1000:1000
RUN python -m unittest discover -s euro -v
CMD ["sh", "euro/start"]

FROM python:3.12-slim-bookworm@sha256:632b142d1919e68b62ff253ce73cec78dc0ea7ae7809f096f50e36311ac3d0b2 AS download
ADD --checksum=sha256:eb2613d8d6dbcfdb6ed1babf9e7cedb031a4294e9ebddeead74b59621a06787a https://github.com/openai/tunnel-client/releases/download/v0.0.23/tunnel-client-v0.0.23-linux-arm64.zip /client.zip
RUN python -m zipfile -e /client.zip /client

FROM scratch AS tunnel
COPY --from=download /etc/ssl/certs/ca-certificates.crt /etc/ssl/certs/ca-certificates.crt
COPY --from=download --chmod=0555 /client/tunnel-client /tunnel-client
COPY --from=download /client/LICENSE /client/NOTICE /client/*-licenses.txt /licenses/
USER 1000:1000
ENTRYPOINT ["/tunnel-client"]
