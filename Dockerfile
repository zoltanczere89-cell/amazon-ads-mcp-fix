$ cat /tmp/claude-0/-home-user/51652339-d18a-563d-9dab-8f3af03ab4cd/scratchpad/repo_check2/amazon-ads-mcp-fix/Dockerfile

# Amazon Ads MCP — overlay image with two build-time fixes:
#
# 1. Sponsored Products / Brands v3 "HTTP 415 Unsupported Media Type" fix
#    (patch.py) — forces the versioned Accept header on v3 endpoints.
#
# 2. OAuth redirect_uri fix (patch_redirect_uri.py) — the base image
#    hardcodes the OAuth callback URL to http://localhost:<port>/auth/callback,
#    which cannot work for a remotely-hosted server. This patch makes it use
#    RAILWAY_PUBLIC_DOMAIN (or PUBLIC_URL) when available.
#    IMPORTANT: the resulting redirect_uri (e.g.
#    https://<service>.up.railway.app/auth/callback) must ALSO be added to
#    the "Allowed Return URLs" of the Login with Amazon security profile for
#    this client_id — this patch alone does not do that, it's an Amazon
#    Developer Console setting.
#
# Base image: NetzSicht/amazon_ads_mcp (unchanged) — everything else
# (dependencies, entrypoint) is inherited from it. Your Railway
# "Custom Start Command" still applies:
#   python -m amazon_ads_mcp.server.mcp_server --transport http --host 0.0.0.0 --port 9080

FROM ghcr.io/netzsicht/amazon_ads_mcp:latest

# Apply the patches (idempotent — safe to rebuild)
COPY patch.py /tmp/patch.py
RUN python3 /tmp/patch.py

COPY patch_redirect_uri.py /tmp/patch_redirect_uri.py
RUN python3 /tmp/patch_redirect_uri.py
