$ cat /tmp/claude-0/-home-user/51652339-d18a-563d-9dab-8f3af03ab4cd/scratchpad/repo_check2/amazon-ads-mcp-fix/patch_redirect_uri.py

#!/usr/bin/env python3
"""Build-time patch for NetzSicht/amazon_ads_mcp.

Fixes the OAuth redirect_uri so it points at this service's real public
address instead of being hardcoded to localhost.

Root cause: OAuthTools.__init__ always builds
    self.redirect_uri = f"http://localhost:{port}/auth/callback"
regardless of where the server actually runs. On a remotely-hosted
deployment (e.g. Railway) this redirect_uri can never work: either Amazon
rejects the authorize request because that URL isn't a registered return
URL for the LWA security profile, or (if it were registered) the user's
browser would be sent to port 9080 on their OWN machine instead of the
server, which nothing is listening on.

This patch makes redirect_uri prefer the platform-provided public domain
when available (Railway sets RAILWAY_PUBLIC_DOMAIN automatically; a generic
PUBLIC_URL is also honored for other hosts), and only falls back to
localhost for genuine local development.

NOTE: fixing this code is necessary but not sufficient on its own — the
exact redirect_uri this now generates (e.g.
https://<service>.up.railway.app/auth/callback) must also be added to the
"Allowed Return URLs" list on the Login with Amazon security profile for
this client_id, or Amazon will still reject the request. See README notes.

Idempotent: safe to run on every build.
"""

import glob
import pathlib
import sys

MARKER = "Prefer platform-provided public domain over hardcoded localhost"

OLD = '''        # Use PORT env var (set at runtime) or settings.mcp_server_port or default to 9080
        import os

        port = os.getenv("PORT") or getattr(settings, "mcp_server_port", None) or 9080
        self.redirect_uri = f"http://localhost:{port}/auth/callback"'''

NEW = '''        # Prefer platform-provided public domain over hardcoded localhost.
        # Railway sets RAILWAY_PUBLIC_DOMAIN automatically for services with
        # a public domain; PUBLIC_URL is honored as a generic override for
        # other hosts. Only fall back to localhost for local development,
        # where a redirect to the developer's own machine is correct.
        import os

        port = os.getenv("PORT") or getattr(settings, "mcp_server_port", None) or 9080
        public_domain = os.getenv("RAILWAY_PUBLIC_DOMAIN") or os.getenv("PUBLIC_URL")
        if public_domain:
            if public_domain.startswith(("http://", "https://")):
                self.redirect_uri = f"{public_domain.rstrip('/')}/auth/callback"
            else:
                self.redirect_uri = f"https://{public_domain}/auth/callback"
        else:
            self.redirect_uri = f"http://localhost:{port}/auth/callback"'''


def candidate_paths():
    """Yield every plausible location of tools/oauth.py inside the image."""
    paths = set()
    paths.add("/app/src/amazon_ads_mcp/tools/oauth.py")
    try:
        import importlib.util

        spec = importlib.util.find_spec("amazon_ads_mcp.tools.oauth")
        if spec and spec.origin:
            paths.add(spec.origin)
    except Exception:
        pass
    for base in ("/app", "/opt", "/usr", "/root"):
        paths.update(
            glob.glob(base + "/**/amazon_ads_mcp/tools/oauth.py", recursive=True)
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
        print("ERROR: tools/oauth.py not found in image", file=sys.stderr)
        return 1

    if patched == 0 and already == 0:
        print(
            "ERROR: found tools/oauth.py but could not apply patch "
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
