# Security Policy

## Supported versions

Only the latest published release of `rancoord` on PyPI receives security fixes.

## Reporting a vulnerability

Please report security issues privately via [GitHub's private vulnerability reporting](https://github.com/hugodscarvalho/rancoord/security/advisories/new) rather than opening a public issue. If that's unavailable, email the maintainer at the address listed in [`pyproject.toml`](pyproject.toml).

Please include:

- The affected version.
- A minimal reproduction.
- The potential impact as you understand it.

## Scope notes

- `nominatim_geocoder` and `osrm_distance` make outbound HTTP requests to third-party services (Nominatim, OSRM) only when you call them explicitly, with a configurable timeout; `import rancoord` performs no network activity.
- RanCoord's export functions (`save_csv`, `save_json`, etc.) write exactly the file path you pass them; they do not sanitize paths beyond what Python's standard library does, so treat path input the same way you would for any file-writing code (don't pass untrusted, unvalidated paths from an external source).
- Releases are published to PyPI exclusively via GitHub Actions using [Trusted Publishing](https://docs.pypi.org/trusted-publishers/) (OIDC) — there is no long-lived PyPI API token to leak.
