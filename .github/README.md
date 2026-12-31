# Marketplace Finder

This fork adds euro price parsing and a private Linux ARM64 setup for
ChatGPT. It offers two read-only tools to search Facebook Marketplace and
retrieve a listing using your own signed-in browser.

* [Run locally and test the price parser](../euro/README.md#local-setup)
* [Run Chromium and the OpenAI tunnel with Docker Compose](../euro/README.md#private-chatgpt-tunnel-on-linux-arm64)
* [Original project documentation](../README.md)

## Update an existing deployment

From the root of a clean checkout tracking this fork's `main`, run

```sh
git pull
docker compose up -d --build
```

Keep the private state directory and `euro/.env` in place. Check both
services with `docker compose ps`. See [AGENTS.md](../AGENTS.md) for the
request flow and verification steps.

The [fork license](../euro/LICENSE) covers the original additions only.
