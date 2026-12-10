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
        request("/da/")
        break
    except OSError:
        time.sleep(0.25)
else:
    raise SystemExit("Nginx did not start")

cases = [
    ("en-US,en;q=0.9,da-DK;q=0.8", "/en/"),
    ("da-DK,da;q=0.9,en-US;q=0.8", "/da/"),
    ("fr-FR,fr;q=0.9,en-US;q=0.8,da-DK;q=0.7", "/en/"),
    ("en-US;q=0.7,da-DK;q=0.9", "/da/"),
    ("en-GB;q=0.8,da-DK;q=0.8", "/en/"),
    ("da-DK;q=0,en-US;q=0.7", "/en/"),
    ("da-DK;q=,en-US;q=0.8", "/en/"),
    ("da-DK;q=invalid,en-US;q=0.8", "/en/"),
    ("da-DK;q=2,en-US;q=1.5", "/da/"),
    ("fr-FR,fr;q=0.9", "/da/"),
    ("", "/da/"),
]

for header, expected in cases:
    status, headers, _ = request("/", header)
    check(status == 302, f"{header!r}: expected 302, got {status}")
    check(
        headers.get("location") == expected,
        f"{header!r}: expected Location {expected}, got {headers.get('location')!r}",
    )
    check(
        "accept-language" in headers.get("vary", "").lower(),
        f"{header!r}: missing Vary: Accept-Language",
    )
    check(
        "no-store" in headers.get("cache-control", "").lower(),
        f"{header!r}: missing Cache-Control: no-store",
    )

status, headers, _ = request("/?from=test", "en-US,en;q=0.9")
check(status == 302, f"query: expected 302, got {status}")
check(
    headers.get("location") == "/en/?from=test",
    f"query: unexpected Location {headers.get('location')!r}",
)

for path, marker in (
    ("/da/", b"Danish test page"),
    ("/en/", b"English test page"),
):
    status, headers, body = request(path, "en-US")
    check(status == 200, f"{path}: expected 200, got {status}")
    check("location" not in headers, f"{path}: language-prefixed path redirected")
    check(marker in body, f"{path}: wrong static page body")

print(f"PASS: root language negotiation and direct /da/, /en/ routes on port {PORT}")
