# Marketplace Finder

This fork runs two read-only tools for a private ChatGPT plugin. The ARM64
host runs Docker Compose from a checkout of the fork's `main` branch.

```text
ChatGPT plugin → OpenAI Secure MCP Tunnel
                          ↑ outbound connection from the host
                   tunnel-client
                          ↓ HTTP over the private Compose network
              marketplace:8000/mcp
                          ↓ Playwright
            Chromium on Xvfb → Facebook Marketplace
```

## Code and access

- The root `compose.yaml` includes `euro/compose.yaml`. The two targets in
  `euro/Dockerfile` build the browser service and the official tunnel client.
  Keep the build context allowlist in `euro/Dockerfile.dockerignore` narrow.
- `euro/serve.py` wraps `src/server.py` for euro prices, city searches and
  canonical Facebook listing links. Preserve the displayed currency and
  separators. Keep the two tools read-only and validate links before
  navigating. Run scheduling and result selection in ChatGPT.
- `euro/runner.py` checks the local bearer credential on every HTTP request.
  Tool calls also need an allowed fingerprint of `_meta["openai/subject"]`.
  Initialization and discovery can omit the subject. Reject missing or
  unknown identities on either tool. Never enroll a caller automatically.
  The subject is client metadata, so keep tunnel access restricted.
- Keep the Platform key mounted only in `tunnel`. Publish no host ports.
  Never commit, print or send credentials, subjects, profiles or resolved
  Compose configuration. Keep secrets and the profile owner-private.
- Keep full Chromium, the startup warm-up and graceful shutdown. A single
  process owns the persistent profile. Stop it before copying that profile.
  Keep the browser cache in RAM and container logs bounded.

## Verify and deploy

From the repository root with Python 3.12 in a virtual environment, run
the offline tests and validate Compose with a dummy ID.

```sh
python -m pip install -r euro/requirements.txt
PYTHONPATH=src python -m unittest discover -s euro -v
TUNNEL_ID=fixture docker compose config --quiet
```

Use the [setup guide](euro/README.md#private-chatgpt-tunnel-on-linux-arm64)
for a new host or to renew Facebook sign-in. For routine updates, confirm
the checkout tracks the intended fork's `main`, then run from the root.

```sh
git pull
docker compose up -d --build
docker compose ps
```

If Docker requires `sudo`, apply it only to Docker commands. Keep Git and
the checkout under the deployment user's account.

Check that both services become healthy. Verify a search and listing lookup
through the private plugin. A healthy tunnel alone cannot confirm Facebook
sign-in. Preserve the configured state directory and `.env` between builds.
Before changing the profile format or browser version, verify a stopped
profile backup and record the working revision for rollback.
