"""The public website and the authenticated pilot-project MCP."""
import hashlib
import hmac
import json
import os
import re
from pathlib import Path
from typing import NamedTuple

from mcp.server import MCPServer
from mcp.server.transport_security import TransportSecuritySettings
from starlette.datastructures import Headers
from starlette.requests import Request
from starlette.responses import PlainTextResponse, Response

PILOT_PROJECTS = (
    "Ballantrae sports complex dome",
    "GO Transit whistle cessation",
    "Speed cameras",
)
STATUS = "Proposed pilot; first council vote to be confirmed"
KEY_FILE = Path("/data/keys.json")
SITE = Path(__file__).resolve().parent / "site"
MEDIA_TYPES = {
    ".css": "text/css",
    ".js": "text/javascript",
    ".jpg": "image/jpeg",
    ".webp": "image/webp",
    ".woff2": "font/woff2",
}
# The page loads nothing from other websites, and the browser enforces it.
PAGE_POLICY = (
    "default-src 'none'; img-src 'self'; font-src 'self'; script-src 'self'; "
    "style-src 'self'; style-src-attr 'unsafe-inline'; "
    "base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
)


class PublicFile(NamedTuple):
    body: bytes
    media_type: str
    headers: dict[str, str]


def load_site() -> dict[str, PublicFile]:
    """Read the whole website into memory: URL path to file. Nothing else is ever public."""

    def public(path: Path, media_type: str, **headers: str) -> PublicFile:
        body = path.read_bytes()
        etag = f'"{hashlib.sha256(body).hexdigest()[:32]}"'
        return PublicFile(body, media_type, {"ETag": etag, "X-Content-Type-Options": "nosniff", **headers})

    page = public(SITE / "index.html", "text/html", **{
        "Cache-Control": "no-cache", "Content-Security-Policy": PAGE_POLICY,
    })
    text = page.body.decode("utf-8")
    if missing := [name for name in PILOT_PROJECTS if name not in text]:
        raise RuntimeError(f"Projects missing from the page: {missing}")
    files = {"/": page}
    for path in sorted((SITE / "static").rglob("*")):
        if path.is_file():  # an unexpected file type stops the start instead of being published
            files["/" + path.relative_to(SITE).as_posix()] = public(
                path, MEDIA_TYPES[path.suffix], **{"Cache-Control": "public, max-age=600"}
            )
    return files


PUBLIC_FILES = load_site()


def load_keys() -> tuple[str, ...]:
    """Read the operator's member-to-key-digest mapping at startup."""
    try:
        members = json.loads(KEY_FILE.read_text(encoding="utf-8"))
        if not isinstance(members, dict) or not all(
            isinstance(digest, str) and re.fullmatch(r"[0-9a-f]{64}", digest)
            for digest in members.values()
        ):
            raise ValueError
    except (OSError, ValueError):
        raise RuntimeError("Missing or invalid /data/keys.json") from None
    return tuple(members.values())


class PersonalKeyAuth:
    """Require a valid bearer key for every request except reading a listed public file."""

    def __init__(self, app, keys: tuple[str, ...]):
        self.app = app
        self.keys = keys

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or (
            scope["path"] in PUBLIC_FILES and scope["method"] in ("GET", "HEAD")
        ):
            await self.app(scope, receive, send)
            return

        headers = Headers(scope=scope).getlist("authorization")
        if len(headers) == 1:
            scheme, _, token = headers[0].partition(" ")
            if scheme.lower() == "bearer" and re.fullmatch(r"[A-Za-z0-9_-]{43}", token):
                digest = hashlib.sha256(token.encode("ascii")).hexdigest()
                if any(hmac.compare_digest(digest, key) for key in self.keys):
                    await self.app(scope, receive, send)
                    return
        response = PlainTextResponse(
            "Unauthorized",
            status_code=401,
            headers={"WWW-Authenticate": "Bearer", "Cache-Control": "no-store"},
        )
        await response(scope, receive, send)


mcp = MCPServer("What Happened After the Vote")


@mcp.tool()
def list_projects() -> list[dict[str, str]]:
    """List the three proposed pilot projects and their confirmation status."""
    return [{"name": name, "status": STATUS} for name in PILOT_PROJECTS]


@mcp.custom_route("/", methods=["GET"])
@mcp.custom_route("/static/{name:path}", methods=["GET"])
async def public_file(request: Request) -> Response:
    file = PUBLIC_FILES.get(request.scope["path"])  # the same path PersonalKeyAuth checked
    if file is None:  # only reachable with a valid key: PersonalKeyAuth refuses unlisted paths
        return PlainTextResponse("Not found", status_code=404)
    known = request.headers.get("if-none-match", "")
    if known.strip() == "*" or file.headers["ETag"] in known:
        return Response(status_code=304, headers=file.headers)
    return Response(file.body, headers=file.headers, media_type=file.media_type)


# The operator configures the exact host(s) accepted by the MCP transport.
hosts = os.environ.get("MCP_ALLOWED_HOSTS", "localhost,localhost:*,127.0.0.1,127.0.0.1:*")
security = TransportSecuritySettings(
    allowed_hosts=[host.strip() for host in hosts.split(",") if host.strip()],
    allowed_origins=[],
)
app = mcp.streamable_http_app(
    stateless_http=True,
    json_response=True,
    transport_security=security,
)
app.router.redirect_slashes = False
app.add_middleware(PersonalKeyAuth, keys=load_keys())
