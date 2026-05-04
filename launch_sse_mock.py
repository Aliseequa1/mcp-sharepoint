"""
Lance le serveur MCP DEMO en mode HTTP/SSE pour Render / Copilot Studio.
Lit le PORT depuis la variable d'environnement (Render l'injecte automatiquement).
"""
import os
from test_mock import mcp

# Render injecte PORT automatiquement, défaut 8000 en local
mcp.settings.port = int(os.environ.get("PORT", 8000))
mcp.settings.host = "0.0.0.0"

if __name__ == "__main__":
    print(f"Serveur MCP démarré sur port {mcp.settings.port}/sse")
    mcp.run(transport="sse")
