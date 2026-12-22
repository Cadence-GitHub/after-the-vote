# The server

The starting point of the coordinator. The public website (site/) describes the three proposed pilot projects; the hosted MCP offers one read-only tool, list_projects. Each project is pending confirmation of its first council vote.

## Local build and test (Linux with Docker)

In this folder:

    docker build -t after-the-vote:site .
    bash tests/run.sh

The Python base image digest and all installed dependency versions are pinned. The test makes disposable keys, starts the container on a dedicated internal isolated bridge with no published ports, runs a Python SDK MCP client and HTTP checks, and cleans up the test container, network and credentials.

## Runtime configuration

The server listens on port 8000 inside the container. The website is at /, with its pictures, fonts, styles and script under /static/, and the Streamable HTTP MCP at /mcp. The app loads every file in site/ at startup and serves exactly those without a key; every other address needs one. A pilot project missing from the page, or an unexpected file type in site/static, prevents startup. MCP clients send an Authorization header with Bearer followed by their personal key.

The operator stores the allowed keys as a JSON object in the external data directory, in keys.json. Map each member's label to the lowercase SHA-256 hex digest of their personal key. Generate each key with Python's secrets.token_urlsafe(32) (43 characters); keep the key itself private, give it only to its member, and store only its digest. The empty object {} denies all keys. A missing or malformed file prevents startup. Restart the container after changing the file to add or revoke keys.

Mount only the data directory at /data, read-only. Its permissions must permit the container's non-root user to read keys.json. Set MCP_ALLOWED_HOSTS to a comma-separated exact host allowlist (including ports if used). The default permits localhost and 127.0.0.1. Use HTTPS at the public endpoint.

Use a dedicated network, non-root user, read-only root filesystem, all Linux capabilities dropped, no-new-privileges and bounded resources. The starter requires no runtime outbound connectivity. The test configuration intentionally has no external connectivity. Live ingress and egress isolation are deployment-specific.
