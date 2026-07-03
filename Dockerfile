# Amazon Ads MCP — overlay image with the Sponsored Products / Brands v3
# "HTTP 415 Unsupported Media Type" fix.
#
# Base image: NetzSicht/amazon_ads_mcp (unchanged). We only apply a small,
# build-time patch to the Accept-header content negotiation so that
# Sponsored Products / Brands v3 endpoints (campaign / keyword / negative /
# placement — both read AND write) receive the required versioned media type
# instead of `application/json`, which Amazon rejects with 415.
#
# Everything else (dependencies, entrypoint) is inherited from the base image.
# Your Railway "Custom Start Command" still applies:
#   python -m amazon_ads_mcp.server.mcp_server --transport http --host 0.0.0.0 --port 9080

FROM ghcr.io/netzsicht/amazon_ads_mcp:latest

# Apply the patch (idempotent — safe to rebuild)
COPY patch.py /tmp/patch.py
RUN python3 /tmp/patch.py
