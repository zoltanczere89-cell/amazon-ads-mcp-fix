$ cat /tmp/claude-0/-home-user/51652339-d18a-563d-9dab-8f3af03ab4cd/scratchpad/repo_check2/amazon-ads-mcp-fix/patch_oauth_scope.py

#!/usr/bin/env python3
"""Build-time patch for NetzSicht/amazon_ads_mcp.

Fixes the OAuth scope requested during start_oauth_flow.

Root cause: OAuthTools.start_oauth_flow hardcodes the legacy scope string
    scope=cpc_advertising:campaign_management
but this app's Login with Amazon security profile was granted the newer
scope name instead:
    advertising::campaign_management
(confirmed directly via the Amazon Ads Advanced Tools Center "My Apps" page
for this client_id). Amazon's authorization server rejects the legacy
string with 400 "An unknown scope was requested" / lwa-invalid-parameter-bad-scope
because that exact string was never assigned to this client_id.

This patch swaps the scope string used to build the authorize URL.

Idempotent: safe to run on every build.
"""

import glob
import pathlib
import sys

MARKER = "advertising::campaign_management"

OLD = '''            f"&scope=cpc_advertising:campaign_management"'''

NEW = '''            f"&scope=advertising::campaign_management"'''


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
