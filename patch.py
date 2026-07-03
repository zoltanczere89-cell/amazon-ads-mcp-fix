#!/usr/bin/env python3
"""Build-time patch for NetzSicht/amazon_ads_mcp.

Fixes the Accept-header content negotiation so Amazon Sponsored Products /
Brands v3 endpoints receive the required versioned media type
(e.g. application/vnd.spCampaign.v3+json) instead of `application/json`,
which Amazon rejects with HTTP 415.

Root cause: the server correctly resolves the versioned request Content-Type,
but only sets the Accept header when one is ABSENT. FastMCP always injects a
generic `application/json` Accept, so the versioned Accept was never applied.

This script overrides only GENERIC Accept headers (application/json, */*, empty)
with the versioned type declared by the OpenAPI spec. Endpoints that only
declare application/json (e.g. v2 profiles) are left untouched, and any
already-specific Accept is preserved — so the working reporting/profiles flows
are unaffected.

Idempotent: safe to run on every build.
"""

import glob
import pathlib
import sys

MARKER = "Amazon SP/SB v3 endpoints reject application/json"

OLD = '''            # Respect pre-existing Accept header from upstream transforms/tools
            if accepts and "Accept" not in request.headers:
                preferred = next(
                    (a for a in accepts if a.startswith("application/vnd.")),
                    accepts[0],
                )
                request.headers["Accept"] = preferred'''

NEW = '''            # Set Accept to the versioned media type when available, overriding
            # generic Accept headers (application/json, */*) that upstream tools
            # (FastMCP) inject. Amazon SP/SB v3 endpoints reject application/json
            # responses with HTTP 415, so the versioned type must be forced.
            if accepts:
                preferred = next(
                    (a for a in accepts if a.startswith("application/vnd.")),
                    accepts[0],
                )
                current_accept = (request.headers.get("Accept") or "").strip().lower()
                if (
                    "Accept" not in request.headers
                    or current_accept in ("", "*/*", "application/json")
                ):
                    request.headers["Accept"] = preferred'''


def candidate_paths():
    """Yield every plausible location of http_client.py inside the image."""
    paths = set()
    # Known runtime location for this image
    paths.add("/app/src/amazon_ads_mcp/utils/http_client.py")
    # Wherever Python would actually import it from
    try:
        import importlib.util

        spec = importlib.util.find_spec("amazon_ads_mcp.utils.http_client")
        if spec and spec.origin:
            paths.add(spec.origin)
    except Exception:
        pass
    # Any other copies (e.g. an installed site-packages copy)
    for base in ("/app", "/opt", "/usr", "/root"):
        paths.update(
            glob.glob(
                base + "/**/amazon_ads_mcp/utils/http_client.py", recursive=True
            )
        )
    return sorted(paths)


def main():
    patched = 0
    already = 0
    mismatched = []
    found = 0

    for sp in candidate_paths():
        p = pathlib.Path(sp)
        if not p.is_file():
            continue
        found += 1
        src = p.read_text()
        if MARKER in src:
            print(f"already patched: {p}")
            already += 1
            continue
        n = src.count(OLD)
        if n == 1:
            p.write_text(src.replace(OLD, NEW))
            print(f"patched: {p}")
            patched += 1
        else:
            mismatched.append(f"{p}: target block found {n} times")

    if found == 0:
        print("ERROR: http_client.py not found in image", file=sys.stderr)
        return 1

    if patched == 0 and already == 0:
        print(
            "ERROR: found http_client.py but could not apply patch "
            "(the base image may differ from the expected version):",
            file=sys.stderr,
        )
        for m in mismatched:
            print("  " + m, file=sys.stderr)
        return 1

    print(f"done. patched={patched} already_patched={already}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
