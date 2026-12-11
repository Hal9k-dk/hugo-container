# Accept-Language Root Redirect Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Serve Danish at `/`, redirect English-preferring visitors to `/en/`, and keep old Danish URLs untouched.

**Architecture:** Nginx uses njs to parse language tags and q-values. Only an English preference produces a redirect; all other requests serve the Danish root file. A disposable Alpine 3.22 Nginx test image exercises the real `nginx.conf` and parser without starting the Hugo application container.

**Tech Stack:** Nginx on Alpine 3.22, `nginx-mod-http-js`, njs, Python standard library, Podman or Docker for the isolated test.

**Spec:** `docs/superpowers/specs/2026-12-10-accept-language-root-redirect.md`

## Global Constraints

- Only exact `/` is negotiated. Direct `/en/...` and all old Danish paths are never redirected.
- Redirect to `/en/` only when English is the preferred supported language; otherwise serve the Danish root.
- Redirect with status 302, preserve query strings, and emit `Vary: Accept-Language` plus `Cache-Control: no-store`.
- Emit a relative `Location` to avoid redirecting HTTPS visitors back to HTTP behind the external proxy.
- `/da/` is neither published nor redirected.
- Do not deploy or modify the external HTTPS proxy.

## Review Focus

- q-values override header order when they differ; equal q-values keep header order.
- Regional tags, unsupported tags, q=0, malformed/empty headers serve Danish instead of redirecting.
- Old Danish paths such as `/kitchenscale/` are served unchanged; `/da/` 404s.
- Query strings survive `/` redirects; root responses vary by `Accept-Language` and are non-cacheable.
- The isolated test uses the same Alpine 3.22 Nginx packages as the application image, but never starts the application container or touches its data volume.

---

### Task 1: Standalone Nginx behavior test

**Files:**
- Create: `tests/nginx-routing/Dockerfile`
- Create: `tests/nginx-routing/run.sh`
- Create: `tests/nginx-routing/test_redirect.py`
- Create: `tests/nginx-routing/www/da/index.html`
- Create: `tests/nginx-routing/www/en/index.html`

**Interfaces:**
- Test runner mounts the repository's `nginx.conf` and `language.js` when present into a disposable Alpine 3.22 Nginx instance.
- Test script accepts an optional port argument; default `18080`.

- [ ] Assert RED against the current config: root with `Accept-Language: en-US,en;q=0.9` returns 200 (root fixture), not the required 302.
- [ ] Keep direct `/da/` and `/en/` fixtures as 200 controls.

### Task 2: Nginx negotiation

**Files:**
- Modify: `Dockerfile`
- Modify: `nginx.conf`
- Create: `language.js`
- Test: `tests/nginx-routing/run.sh`

**Interfaces:**
- `language.js` exports `preferred(request) -> "da" | "en"`, reading `$http_accept_language`.
- `nginx.conf` uses `js_set $preferred_language language.preferred` and a `location = /` redirect.

- [ ] Install `nginx-mod-http-js` and copy `language.js` into the runtime image.
- [ ] Load `/etc/nginx/modules/*.conf`; configure the exact root route with 302, relative target, query preservation, `Vary`, and `no-store`.
- [ ] Run the standalone test; expect all language, q-value, fallback, query, cache-header, and direct-path cases to pass.
- [ ] Run `nginx -t` in the disposable test instance and build the application image; do not run or deploy it.

### Task 3: Final verification

**Files:**
- Verify: `nginx.conf`, `language.js`, `Dockerfile`
- Verify: test files from Task 1

- [ ] Re-run the standalone test from a clean image build.
- [ ] Check `git diff --check` and confirm only the planned files changed.
- [ ] Commit the container change; leave it local for review.
