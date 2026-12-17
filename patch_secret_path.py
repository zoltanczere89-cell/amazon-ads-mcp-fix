#!/usr/bin/env python3
"""Build-time patch: serve the MCP endpoint on a secret path.

If MCP_PATH is set (e.g. /mcp/<64 random hex chars>), the server only answers
there; the old public /mcp path returns 404. Unset = old behaviour (/mcp).
The secret path works with every client (Claude Code, claude.ai connectors,
cloud routines), because they only need the URL. Idempotent.
"""
import glob, pathlib, sys

OLD = """                port=args.port,
                stateless_http=True,
            )"""
NEW = """                port=args.port,
                stateless_http=True,
                path=os.environ.get("MCP_PATH") or "/mcp",
            )"""
MARK = 'os.environ.get("MCP_PATH")'

paths = set(glob.glob("/app/**/amazon_ads_mcp/server/mcp_server.py", recursive=True))
for base in ("/opt", "/usr", "/root"):
    paths.update(glob.glob(base + "/**/amazon_ads_mcp/server/mcp_server.py", recursive=True))
done = 0
for sp in sorted(paths):
    p = pathlib.Path(sp); s = p.read_text()
    if MARK in s: done += 1; continue
    if OLD not in s: print(f"[secret-path] pattern not found in {sp}", file=sys.stderr); continue
    p.write_text(s.replace(OLD, NEW, 1)); done += 1; print(f"[secret-path] patched {sp}")
if not done: sys.exit("[secret-path] nothing patched")
