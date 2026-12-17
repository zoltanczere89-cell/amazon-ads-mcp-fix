# Amazon Ads MCP — overlay image with three build-time fixes:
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
# 3. OAuth scope fix (patch_oauth_scope.py) — the base image requests the
#    legacy scope string cpc_advertising:campaign_management, but this
#    client_id's Login with Amazon security profile was granted the newer
#    scope name advertising::campaign_management instead (confirmed via the
#    Amazon Ads Advanced Tools Center "My Apps" page). Requesting the wrong
#    string gets a 400 "unknown scope" from Amazon before login even loads.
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

COPY patch_oauth_scope.py /tmp/patch_oauth_scope.py
RUN python3 /tmp/patch_oauth_scope.py

# 4. Secret path (patch_secret_path.py): with MCP_PATH set, the endpoint is
#    only reachable on that path; plain /mcp returns 404.
COPY patch_secret_path.py /tmp/patch_secret_path.py
RUN python3 /tmp/patch_secret_path.py
