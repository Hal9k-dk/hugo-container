#!/usr/bin/env python3
"""Black-box checks for root Accept-Language negotiation in standalone Nginx."""

from http.client import HTTPConnection
import sys
import time


PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 18080


def request(path="/", accept_language=None):
    headers = {}
    if accept_language is not None:
        headers["Accept-Language"] = accept_language
    connection = HTTPConnection("127.0.0.1", PORT, timeout=3)
    connection.request("GET", path, headers=headers)
    response = connection.getresponse()
    result = (
        response.status,
        {key.lower(): value for key, value in response.getheaders()},
        response.read(),
    )
    connection.close()
    return result


def check(condition, message):
    if not condition:
        raise AssertionError(message)


for _ in range(40):
    try:
        request("/")
        break
    except OSError:
        time.sleep(0.25)
else:
    raise SystemExit("Nginx did not start")

for header in (
    "da-DK,da;q=0.9,en-US;q=0.8",
    "fr-FR,fr;q=0.9",
    "",
):
    status, headers, body = request("/", header)
    check(status == 200, f"{header!r}: expected Danish 200, got {status}")
    check("location" not in headers, f"{header!r}: Danish root must not redirect")
    check(b"Danish test page" in body, f"{header!r}: wrong root body")
    check("accept-language" in headers.get("vary", "").lower(), f"{header!r}: missing Vary")
    check("no-store" in headers.get("cache-control", "").lower(), f"{header!r}: missing no-store")

for header in (
    "en-US,en;q=0.9,da-DK;q=0.8",
    "en-GB;q=0.8,da-DK;q=0.8",
    "da-DK;q=0.1,en-US;q=0.9",
):
    status, headers, _ = request("/", header)
    check(status == 302, f"{header!r}: expected 302, got {status}")
    check(headers.get("location") == "/en/", f"{header!r}: expected Location /en/, got {headers.get('location')!r}")
    check("accept-language" in headers.get("vary", "").lower(), f"{header!r}: missing Vary")
    check("no-store" in headers.get("cache-control", "").lower(), f"{header!r}: missing no-store")

status, headers, _ = request("/?from=test", "en-US,en;q=0.9")
check(status == 302, f"query: expected 302, got {status}")
check(headers.get("location") == "/en/?from=test", f"query: unexpected Location {headers.get('location')!r}")

for path, marker in (
    ("/en/", b"English test page"),
    ("/kitchenscale/", b"Old Danish page"),
):
    status, headers, body = request(path, "en-US")
    check(status == 200, f"{path}: expected 200, got {status}")
    check("location" not in headers, f"{path}: existing page must not redirect")
    check(marker in body, f"{path}: wrong static page body")

status, _, _ = request("/da/", "da-DK")
check(status == 404, f"/da/ must 404, got {status}")

print(f"PASS: Danish root, English redirect, old URLs, and no /da on port {PORT}")
