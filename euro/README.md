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

## License

The [MIT + NO CLAUDE 1.0 license](LICENSE) (LicenseRef-MITNC-1.0) applies
only to the original files in this directory and the euro test workflow.
The upstream project is unchanged and supplies no license grant in this
revision. This license grants no rights to the upstream files.
