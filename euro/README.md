# Marketplace Finder with euro prices

Run this entry point from the repository root to recognize prices such as
`€450`, `1.250,50 €` and `CA$1,200` on search cards and listing pages.
The price keeps its original formatting. A price on its own line no longer
becomes the title.

## Local setup

Use Python 3.12. Run the tests without a Facebook account or a browser.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r euro/requirements.txt
PYTHONPATH=src python -m unittest discover -s euro -v
```

For interactive use, install Chromium and sign in using a separate profile.

```sh
python -m playwright install chromium
python src/server.py login
```

Set `MCP_AUTH_TOKEN` through your secret manager. With the default loopback
binding, a client connects to `http://127.0.0.1:8000/mcp` and sends the token
as a bearer credential. Use full Chromium with a display or Xvfb.

```sh
FB_HEADLESS=0 PYTHONPATH=src python euro/serve.py
```

Only grant access to users allowed to use the signed-in Facebook account.
Never publish the browser profile, tokens, logs or OAuth state. Facebook
restricts automated access. Check that you have permission before use.

The two read-only tools accept city searches and canonical listing links.
Use a Marketplace slug such as `athens` or `thessaloniki`. Search results can
include nearby places. This entry point omits the North American radius
filter and rental-specific filters. It does not set up a public tunnel.

## Private ChatGPT tunnel on Linux ARM64

Use the [Compose file](compose.yaml) with Docker Engine and a current
Compose plugin. Both services run as UID and GID 1000, restart with Docker
and publish no ports. Each keeps at most two 512 KiB log files. Chromium
uses Xvfb, a persistent profile and a temporary cache.

The tunnel client authenticates to the server with a local bearer token.
For each tool call, the server also checks the SHA-256 fingerprint of the
exact UTF-8 [ChatGPT subject](https://developers.openai.com/plugins/reference#_meta-fields-the-client-provides).
Missing or unknown subjects are denied. Initialization and discovery only
require the bearer token. This identifier is client metadata. Keep the
tunnel private and use [OAuth](https://developers.openai.com/plugins/build/auth)
if you need independently verified user identity.

From the `euro/` directory, prepare a **new** installation as the profile
owner. For an existing installation, skip to [updates](#updates).

```sh
umask 077
mkdir -p state/profile/Default/Cache
printf 'Bearer %s\n' "$(openssl rand -hex 32)" > state/local_auth
```

Set `TUNNEL_ID` in the ignored `euro/.env` file. Optionally set
`FB_DEFAULT_CITY` there (default `athens`). To keep all browser and
credential files outside Git, set `MARKETPLACE_STATE_DIR` to an absolute
directory and use it in place of `state/` in every setup step, including
the commands above. Keep the directory private and owned by UID 1000.
Create two private files.

* Put the restricted [OpenAI tunnel key](https://developers.openai.com/api/docs/guides/secure-mcp-tunnels)
  with Tunnels Read + Use in `state/platform_key`. Only the tunnel mounts it.
* Put one verified lowercase SHA-256 digest per line in
  `state/allowed_subjects`. This setup requires a known fingerprint from a
  controlled tool call by the intended account. Never auto-enroll the first
  caller, log raw subjects or use a session ID. An empty or malformed file
  stops startup.

```sh
chmod 400 state/local_auth state/platform_key state/allowed_subjects
docker compose build
docker compose up -d --wait marketplace
```

For the default Compose project, run `python3 euro/login.py SSH_HOST` from
the repository root on a workstation with TigerVNC's `vncviewer` on PATH.
The helper needs a trusted SSH host key, key-based login and noninteractive
`sudo docker` on the host. Sign in at `https://www.facebook.com/login`,
verify Marketplace opens under your account, then close only the viewer.
The single-use VNC connection travels over SSH.

On the host, run `docker compose up -d --wait` to connect the tunnel.
Select that tunnel in the private ChatGPT app. After an allowlist change,
run `docker compose up -d --force-recreate --no-deps --wait marketplace`.
Use `docker compose down` to stop access and retain the profile and secrets.

## Updates

Run these commands from the repository root on the fork's `main` branch.
The [root Compose file](../compose.yaml) loads the same project, profile
and credentials as the file in this directory.

```sh
git pull
docker compose up -d --build
```

If Docker requires `sudo`, use `git pull && sudo docker compose up -d --build`.
Check `docker compose ps` and try a search once both services are healthy.
Keep `euro/.env` and the state directory intact. Never regenerate credentials
or launch another Chromium process against a running profile. For a profile
backup, stop both services before copying the private directory and verify
the copy before the upgrade. Facebook can still expire a session.

## License

The [MIT + NO CLAUDE 1.0 license](LICENSE) (LicenseRef-MITNC-1.0) applies
to the original files in this directory, the fork README, the test workflow,
the root Compose file and the new agent guide. The upstream revision supplies
no license grant. This license grants no rights to upstream files.
