"""Exercise the running container via a real MCP client and HTTP requests."""
import asyncio
import json
import re
import sys
from pathlib import Path

import httpx2
from mcp import Client
from mcp.client.streamable_http import streamable_http_client

BASE = "http://after-the-vote:8000"
URL = BASE + "/mcp"
NAMES = [
    "Ballantrae sports complex dome",
    "GO Transit whistle cessation",
    "Speed cameras",
]
KEYS = json.load(sys.stdin)
BODY = {
    "jsonrpc": "2.0", "id": 1, "method": "tools/call",
    "params": {"name": "list_projects", "arguments": {}},
}


async def main():
    async with httpx2.AsyncClient(timeout=10, trust_env=False) as http:
        for attempt in range(30):
            try:
                response = await http.get(BASE)
                if response.status_code == 200:
                    break
            except httpx2.TransportError:
                pass
            await asyncio.sleep(1)
        else:
            raise RuntimeError("Web server did not become ready")
        assert all(name in response.text for name in NAMES)
        assert all(text in response.text for text in (
            "What Happened After the Vote", "Viewer", "Contributor",
            "https://github.com/Cadence-GitHub/after-the-vote",
            "To take part, contact AI Circle for a key", "first council vote",
            "Streamable HTTP",
        ))
        print("PASS public landing page, content and links")

        # Every file of the site, and nothing else, is public. This image holds the same files.
        site = Path("/app/site")
        static = {path.relative_to(site).as_posix(): path for path in site.rglob("*") if path.is_file()}
        assert static.pop("index.html").read_bytes() == response.content
        policy = response.headers["content-security-policy"]
        assert "default-src 'none'" in policy and "script-src 'self';" in policy, policy
        assert response.headers["content-type"].startswith("text/html")
        types = {".css": "text/css", ".js": "text/javascript", ".jpg": "image/jpeg", ".webp": "image/webp", ".woff2": "font/woff2"}
        for name, path in static.items():
            url = f"{BASE}/{name}"
            got, head, post = await http.get(url), await http.head(url), await http.post(url)
            assert got.status_code == head.status_code == 200 and got.content == path.read_bytes() and not head.content, name
            assert got.headers["content-type"].split(";")[0] == types[path.suffix], (name, got.headers["content-type"])
            assert post.status_code == 401, (name, post.status_code)
            tag = got.headers["etag"]
            for known, status in ((tag, 304), (f'"other", W/{tag}', 304), ("*", 304), ('"other"', 200)):
                again = await http.get(url, headers={"If-None-Match": known})
                assert again.status_code == status and bool(again.content) == (status == 200), (name, known, again.status_code)
        print(f"PASS all {len(static)} site files public, correct and read-only")

        # Everything the page, styles and script ask for exists.
        css = static["static/site.css"].read_text()
        script = static["static/site.js"].read_text()
        used = set(re.findall(r"static/[\w./-]+\.\w+", response.text)) | {"static/" + u for u in re.findall(r"url\(([^)]+)\)", css)}
        for kind, sizes in (("wide", (1440, 2560)), ("tall", (800, 1290))):
            used |= {f"static/img/{kind}-{layer}-{size}.webp" for size in sizes for layer in ("white", "cut-whistles", "cut-cameras", "cut-dome")}
        assert "static/img/${kind}-${name}-${a}.webp" in script
        assert not used - set(static), used - set(static)
        assert not set(static) - used, set(static) - used
        print("PASS every file the page uses exists, and no unused file is published")

        for path in (
            "/static", "/static/", "/static/img/", "/static/none.webp", "/static//site.css", "/static/site.css/",
            "/static/%2e%2e/app.py", "/static/..%2fapp.py", "/static/..%2f..%2fdata/keys.json", "/static/%2e%2e/mcp",
            "/static/SITE.CSS", "/index.html", "/site/index.html", "/app.py", "/data/keys.json", "/favicon.ico", "//",
        ):
            for method in ("GET", "HEAD", "POST"):
                refused = await http.request(method, BASE + path)
                assert refused.status_code == 401, (method, path, refused.status_code)
        for path in ("/static/none.webp", "/static/%2e%2e/app.py", "/static/..%2f..%2fdata/keys.json"):
            absent = await http.get(BASE + path, headers={"Authorization": "Bearer " + KEYS[0]})
            assert absent.status_code == 404, (path, absent.status_code)
        for path in ("/static/../app.py", "/static/../mcp", "/static/site.css/../../data/keys.json", "/./static/site.css", "/static/site.css%00", "/static/site.css%3Fx"):
            reader, writer = await asyncio.open_connection("after-the-vote", 8000)  # sent exactly as written
            writer.write(f"GET {path} HTTP/1.1\r\nHost: after-the-vote:8000\r\nConnection: close\r\n\r\n".encode())
            status = (await reader.readline()).split()[1]
            writer.close()
            assert status in (b"400", b"401"), (path, status)
        print("PASS unlisted, disguised and private paths refused without a key, and absent with one")

        for headers in (
            {},
            {"Authorization": "Bearer " + "x" * 43},
            {"Authorization": "Basic " + KEYS[0]},
            {"Authorization": "Bearer"},
            {"Authorization": "Bearer " + KEYS[0] + "suffix"},
        ):
            for method in ("GET", "POST", "DELETE"):
                response = await http.request(method, URL, headers=headers, json=BODY)
                assert response.status_code == 401, (method, response.status_code)
                assert response.headers["www-authenticate"] == "Bearer"
        for path in ("/mcp/", "/%6dcp"):
            response = await http.post(BASE + path, json=BODY)
            assert response.status_code == 401
        response = await http.post(
            URL + "?key=" + KEYS[0], json=BODY
        )
        assert response.status_code == 401
        response = await http.post(
            URL, headers=[
                ("Authorization", "Bearer " + KEYS[0]),
                ("Authorization", "Bearer " + KEYS[0]),
            ], json=BODY
        )
        assert response.status_code == 401
        print("PASS missing, invalid, malformed, query and duplicate keys denied on MCP")

        headers = {
            "Authorization": "Bearer " + KEYS[0],
            "Accept": "application/json, text/event-stream",
            "MCP-Protocol-Version": "2025-11-25",
        }
        response = await http.post(URL, headers={**headers, "Host": "wrong.example"}, json=BODY)
        assert response.status_code == 421, response.status_code
        response = await http.post(URL, headers={**headers, "Origin": "https://wrong.example"}, json=BODY)
        assert response.status_code == 403, response.status_code
        print("PASS hostile Host and Origin rejected")

    for key, mode in zip(KEYS, ("auto", "legacy"), strict=True):
        async with httpx2.AsyncClient(
            headers={"Authorization": "Bearer " + key}, timeout=10, trust_env=False
        ) as http:
            transport = streamable_http_client(URL, http_client=http)
            async with Client(transport, mode=mode) as client:
                tools = await client.list_tools()
                assert [tool.name for tool in tools.tools] == ["list_projects"]
                result = await client.call_tool("list_projects", {})
                assert not result.is_error
                projects = result.structured_content["result"]
                assert [project["name"] for project in projects] == NAMES, projects
                assert all("first council vote to be confirmed" in project["status"] for project in projects)
                print(f"PASS real MCP client {client.protocol_version}: one tool, three proposed projects")

    # A client that got authorization earlier cannot skip it for a later call.
    async with httpx2.AsyncClient(timeout=10, trust_env=False) as http:
        response = await http.post(URL, json=BODY)
        assert response.status_code == 401
    print("PASS authentication required again after successful tool calls")


if __name__ == "__main__":
    asyncio.run(main())
