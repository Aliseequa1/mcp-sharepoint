"""
Serveur MCP DEMO pour Render.
- /health  → health check pour Render
- /sse     → endpoint MCP pour Copilot Studio
"""
import os
import uvicorn
from starlette.applications import Starlette
from starlette.routing import Route, Mount
from starlette.responses import JSONResponse
from test_mock import mcp

async def health(request):
    return JSONResponse({"status": "ok", "service": "MCP SharePoint"})

# App FastMCP SSE
sse_app = mcp.sse_app()

# App principale avec health check + SSE
app = Starlette(routes=[
    Route("/",       health),
    Route("/health", health),
    Mount("/",       app=sse_app),
])

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    print(f"Serveur MCP démarré sur port {port}")
    print(f"  /health → health check")
    print(f"  /sse    → endpoint Copilot Studio")
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=port,
        proxy_headers=True,
        forwarded_allow_ips="*",
    )
