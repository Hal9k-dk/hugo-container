# Accept-Language root redirect

## Intent

Serve the Danish site at `/`. When a browser prefers English, redirect `/` to
`/en/`; every other visitor receives the Danish root page. Keep language-prefixed
URLs unchanged, and do not publish or redirect `/da/`.

## Decisions

- Use the container's Nginx layer: Hugo generates static files and cannot read
  request headers.
- Parse language tags and q-values with Nginx's `nginx-mod-http-js` (njs).
  Prefer the supported language with the highest positive q-value; use header
  order to break ties. Treat regional tags such as `en-US` as `en`.
- Redirect only when the preferred language is English. Danish, unsupported, and
  empty preferences serve the Danish root page.
- Return a temporary `302`, preserve the query string, emit
  `Vary: Accept-Language` and `Cache-Control: no-store`, and use a relative
  `Location` so HTTPS reverse proxies do not downgrade the redirect.
- Validate the behavior in a disposable Alpine 3.22 Nginx instance before
  changing the application image.
- The site publishes Danish at the root; no chooser page and no `/da/` tree exist.

## Approaches

- Keep client-side language selection: no Nginx change, but HTML is delivered
  before selection and it cannot act on the request header at the server.
- Nginx `map` regex: smallest dependency surface, but awkward to correctly
  honor q-value priorities.
- Nginx njs (chosen): one small Alpine module plus a short parser, so the
  server can honor q-values without touching content routes or the HTTPS proxy.

## Non-goals

- No redirect or trailing alias for `/da/...`; it is not a published path.
- No TLS, reverse-proxy, deploy-pipeline, translation, or article-content changes.
- No production-container run or deployment as part of this change.

## Constraints

- The runtime image is Alpine 3.22 with Nginx installed from Alpine packages.
- The Nginx configuration is baked into the image; changing it requires an
  image rebuild and redeployment.
- The external HTTPS reverse proxy remains outside this repository.
