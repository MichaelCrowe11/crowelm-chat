# crowelm-chat

A fork of Open WebUI that serves a browser chat interface for language models, themed and rate-capped for the CroweLM chat service.

The base is [Open WebUI](https://github.com/open-webui/open-webui) by Timothy Jaeryang Baek and Open WebUI Inc. Everything that makes this a chat application is theirs. The Crowe changes on this branch are a theme, a daily message cap for free accounts, a passthrough for extra streaming frames, renamed strings, and one Keycloak setup script.

## Status

Early stage. The Open WebUI base runs. The Crowe layer does not yet do everything it is meant to: the web client does not render the extra `crowe` streaming frames the backend forwards; `open-webui --help` crashes on the pinned typer 0.15.1 with click 8.5.0; the Frontend Build workflow on `main` fails at its formatting step (last push, 2026-08-06); `ruff format --check` flags the three backend files this fork touches; `main` is at 0.9.6 while pull request #2 carries 0.11.0 and states that production is built from that branch, not from `main`; pull request #6, which restores upstream branding for license compliance, is open and unmerged.

## Install and first run

Requirements from the repository: Python 3.11 or 3.12 (`pyproject.toml`), Node 18.13 to 22 (`package.json` engines), `uv`. We ran the commands below on 2026-09-10 on macOS with uv 0.11.23, Python 3.12 via uv, and Node 26.5.0. The build hook in `hatch_build.py` runs `npm install --force`, which bypassed the Node engine check.

```sh
git clone https://github.com/MichaelCrowe11/crowelm-chat
cd crowelm-chat
uv sync --python 3.12
```

Last lines of the output (the first pass also printed the 343 resolved packages):

```
Resolved 343 packages in 8ms
   Building open-webui @ file:///private/tmp/readme-makeover/crowelm-chat
      Built open-webui @ file:///private/tmp/readme-makeover/crowelm-chat
Prepared 1 package in 2m 24s
Installed 1 package in 64ms
 + open-webui==0.9.6 (from file:///private/tmp/readme-makeover/crowelm-chat)
```

That step also built the web client into `build/`.

```sh
uv run open-webui main --version
```

```
Open WebUI version: 0.9.6
```

```sh
uv run open-webui --help
```

This crashes. Last line of the output:

```
TypeError: Parameter.make_metavar() missing 1 required positional argument: 'ctx'
```

To serve the built client from a source checkout, copy the build where the package expects it, then start the server:

```sh
cp -R build backend/open_webui/frontend
cd backend
WEBUI_SECRET_KEY=readme-local-test ../.venv/bin/open-webui serve --host 127.0.0.1 --port 8089
```

The log runs the database migrations, downloads the `sentence-transformers/all-MiniLM-L6-v2` embedding model on first start, then prints:

```
INFO:     Started server process [44578]
INFO:     Waiting for application startup.
```

In a second shell:

```sh
curl -s http://127.0.0.1:8089/health
curl -s http://127.0.0.1:8089/api/version
curl -s http://127.0.0.1:8089/ | grep -o '<title>[^<]*</title>'
```

```
{"status":true}
{"version":"0.9.6","deployment_id":""}
<title>CroweLM Chat</title>
```

`/api/config` reported `"name": "Open WebUI"` because `WEBUI_NAME` was not set; the served name comes from that variable at deploy time.

Two things we saw in this run:

- `open-webui serve` empties `backend/open_webui/static/` and refills it from the frontend build (`backend/open_webui/config.py`, lines 155 to 199). Without the copy step above, the tracked files there are deleted. `git checkout -- backend/open_webui/static` restores them.
- `uv run` rewrote `uv.lock` (lock revision 2 to 3). `git checkout -- uv.lock` restores it.

Not run here: the Docker build (`Dockerfile`, `docker-compose.yaml`), `npm run check`, `npm run format`, the vitest unit tests, and any chat against a model. No Ollama or OpenAI-compatible endpoint was configured.

## What runs today

- Open WebUI 0.9.6, backend and web client (`package.json`, `/api/version`).
- A daily message cap for free accounts: `backend/open_webui/utils/crowelm_limits.py`, called once from `process_chat_payload` in `backend/open_webui/utils/middleware.py`. The default is 15 messages per rolling day (`CROWELM_FREE_DAILY_LIMIT`). Admins and members of the groups named by `CROWELM_PRO_GROUP_ID` and `CROWELM_MAX_GROUP_ID` are not capped. Over the cap the server answers HTTP 429 with the `CROWELM_UPGRADE_URL` link. On any internal error the check lets the request through.
- A passthrough for a `crowe` field on chat completion chunks: `openai_chat_chunk_message_template` in `backend/open_webui/utils/misc.py` accepts it, and the streaming handler in `utils/middleware.py` forwards it to the browser as a `chat:completion` event. Nothing in `src/` reads it.
- The theme: a gold ramp in `tailwind.config.js` aliased onto the `sky`, `blue`, `indigo`, `emerald`, and `primary` colour families and a neutral grey ladder; `backend/open_webui/static/custom.css`; self-hosted Fraunces, Inter, and JetBrains Mono under `backend/open_webui/static/fonts/` with their OFL notices; marks and wordmarks under `backend/open_webui/static/brand/`.
- The name "CroweLM Chat" in `src/app.html` (title), `backend/open_webui/main.py` (FastAPI title), `backend/open_webui/constants.py` and `backend/open_webui/routers/openai.py` (error strings), `src/routes/+layout.svelte` (notification titles), `static/opensearch.xml`, and the en-US strings. `backend/open_webui/env.py` no longer appends " (Open WebUI)" to a custom `WEBUI_NAME`.
- `scripts/create-crowelm-chat-client.sh`: creates or updates a confidential OpenID Connect client called `crowelm-chat` in the Crowe ID Keycloak realm at `id.crowelogic.com`, with redirect URIs on `crowelm.com` and a mapper that emits the `tier` claim. It needs `gcloud` access to the `crowe-id` project and writes the client secret to a local file with mode 0600.
- `Dockerfile` sets `NODE_OPTIONS=--max-old-space-size=4096` for the web client build.
- Workflows under `.github/workflows/`: Python CI (ruff format check on 3.11 and 3.12), Frontend Build (`npm install --force`, format, i18n parse, build, vitest), Docker image build to `ghcr.io` under this repository name, Release, and upstream's Release to PyPI, which targets the `open-webui` package on pypi.org and would not succeed from this fork. All have 90-minute or shorter timeouts.

## Roadmap (not built)

`docs/crowelm/specs/` holds a design draft dated 2026-06-02. It describes a streaming renderer in the web client (spinner, reasoning panel, stage chips, live code block, telemetry footer), an app and connector catalogue, and a publish step. None of that is in `src/`. It also names a gateway and a virtual machine that are not in this repository.

Open pull requests: #2 upgrades the fork to Open WebUI 0.11.0; #6 restores the upstream Open WebUI branding.

## Limits

This is a chat front end. It holds no model weights and no training code. It talks to whatever Ollama or OpenAI-compatible endpoint is set in the environment (`OLLAMA_BASE_URL`, `OPENAI_API_BASE_URL` in `.env.example`); nothing in this repository answers a prompt on its own.

The free-account cap depends on group IDs and an upgrade URL supplied at deploy time. The defaults in `crowelm_limits.py` are one deployment's values. No price is stated anywhere in the code.

Clause 4 of `LICENSE` restricts altering, removing, or replacing Open WebUI branding, with exceptions the file spells out. This branch changes the visible name and marks. Pull request #6 exists to restore the upstream branding. Whether this branch may be deployed as it stands is not settled inside this repository. Read `LICENSE` before deploying.

The Crowe additions have no tests. The security posture is upstream's; we have not reviewed it. `main` is not the branch pull request #6 says is deployed.

## License and contact

`LICENSE` is the Open WebUI License. `LICENSE_NOTICE` and `LICENSE_HISTORY` record which commits fall under MIT, BSD 3-Clause, and the Open WebUI License. `pyproject.toml` points at the `LICENSE` file. The Crowe changes are published under the same terms as the rest of this repository.

Contact: michael@crowelogic.com
