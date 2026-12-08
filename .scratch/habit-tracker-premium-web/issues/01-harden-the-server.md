# 01: Harden the server

**What to build:** Close the security holes the audit found (`../audit.md` §5 and §4.3, §4.6) before any redesign:
- **Static files:** serve them from a start-up whitelist only, so path tricks such as `..%5c` and `C:%5c` get 404.
- **Writes:** require JSON and a same-origin request.
- **Hosts:** allow only the server's own host names.
- **Bodies:** cap them at 16 KB and reject a bad `Content-Length` with 400. Parse bodies only for API writes, inside the error handling.
- **HEAD:** treat it as GET without a body.
- **Headers:** add the security headers.

LAN stays the default, `--local` still works, and the printed warning stays.

Spec: `.scratch/habit-tracker-premium-web/spec.md` (stories 1-5; Implementation Decisions on static serving, writes, headers)

**Blocked by:** None (can start immediately)

**Status:** done

- [x] Tests: `GET /..%5capi.py`, `/css/..%5c..%5capi.py`, `/C:%5cWindows%5cwin.ini`, `/%2e%2e/...`, `//etc/passwd`, a NUL in the path → 404, and the content never leaks
- [x] Tests: a write with `text/plain`, with a foreign `Origin`, or with `Sec-Fetch-Site: cross-site` is refused (403) and changes nothing; a write with a foreign `Host` is refused; same-origin JSON writes still work
- [x] Tests: a 20 KB body gives 413; `Content-Length: abc` gives 400; a JSON body on `GET /` is ignored (200); `HEAD /` gives 200 with no body
- [x] Tests: every response has `X-Content-Type-Options`, `Referrer-Policy` and the CSP header
- [x] The current app still works in a browser (the JS sends `Content-Type: application/json`), checked by hand
- [x] All existing tests still pass

## Comments

- Closed: merged into `premium-web` at b8ddbdd; code-review fixes merged at 8ed1ff9 (409 tests pass).
