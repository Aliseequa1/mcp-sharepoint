"""
MCP Server – SharePoint custom column reader
Récupère les valeurs de colonnes personnalisées sur les fichiers SharePoint
via Microsoft Graph API + authentification MSAL (device code flow).
"""

import json
import os

import msal
import requests
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP
from pydantic import BaseModel, Field

load_dotenv()

# ── Configuration ──────────────────────────────────────────────────────────────
TENANT_ID  = os.getenv("SHAREPOINT_TENANT_ID", "helpline.onmicrosoft.com")
CLIENT_ID  = os.environ["SHAREPOINT_CLIENT_ID"]          # obligatoire
SITE_HOST  = "helpline.sharepoint.com"
SITE_PATH  = "/sites/BCAuto-taggerAgentSharepoint"
GRAPH_BASE = "https://graph.microsoft.com/v1.0"
SCOPES     = ["https://graph.microsoft.com/Sites.Read.All"]
TOKEN_CACHE_FILE = ".token_cache.json"

# Colonnes personnalisées cibles (display names SharePoint)
TARGET_COLUMNS = [
    "Client",
    "Secteur d'activité",
    "Practice",
    "Type de mission",
    "Short description",
    "Statut de tagging",
]

# Variantes de noms pour la bibliothèque Documents (SharePoint FR/EN)
LIBRARY_ALIASES = {"documents", "shared documents", "documents partages", "documents partagés"}

# ── Authentification MSAL ──────────────────────────────────────────────────────

def _load_cache() -> msal.SerializableTokenCache:
    cache = msal.SerializableTokenCache()
    if os.path.exists(TOKEN_CACHE_FILE):
        with open(TOKEN_CACHE_FILE) as f:
            cache.deserialize(f.read())
    return cache


def _save_cache(cache: msal.SerializableTokenCache) -> None:
    if cache.has_state_changed:
        with open(TOKEN_CACHE_FILE, "w") as f:
            f.write(cache.serialize())


def get_token() -> str:
    """Retourne un access token valide (silencieux ou via device code flow)."""
    cache = _load_cache()
    app = msal.PublicClientApplication(
        CLIENT_ID,
        authority=f"https://login.microsoftonline.com/{TENANT_ID}",
        token_cache=cache,
    )

    result = None
    accounts = app.get_accounts()
    if accounts:
        result = app.acquire_token_silent(SCOPES, account=accounts[0])

    if not result:
        # Première fois : demande d'authentification via device code
        flow = app.initiate_device_flow(scopes=SCOPES)
        if "user_code" not in flow:
            raise RuntimeError(f"Impossible de créer le device flow: {flow}")
        print("\n" + flow["message"] + "\n", flush=True)
        result = app.acquire_token_by_device_flow(flow)

    _save_cache(cache)

    if "access_token" not in result:
        raise RuntimeError(
            f"Échec d'authentification: {result.get('error_description', result)}"
        )
    return result["access_token"]


# ── Client Graph API ───────────────────────────────────────────────────────────

def graph_get(path: str, token: str, params: dict | None = None) -> dict:
    """Effectue un GET sur Microsoft Graph et retourne le JSON."""
    url = f"{GRAPH_BASE}{path}" if not path.startswith("http") else path
    resp = requests.get(
        url,
        headers={"Authorization": f"Bearer {token}"},
        params=params,
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()


def graph_get_all(path: str, token: str, params: dict | None = None) -> list:
    """Parcourt la pagination Graph (@odata.nextLink) et retourne tous les items."""
    data = graph_get(path, token, params)
    items = data.get("value", [])
    while next_link := data.get("@odata.nextLink"):
        data = graph_get(next_link, token)
        items.extend(data.get("value", []))
    return items


# ── Helpers SharePoint ─────────────────────────────────────────────────────────

def get_site_id(token: str) -> str:
    data = graph_get(f"/sites/{SITE_HOST}:{SITE_PATH}", token)
    return data["id"]


def get_drive_id(site_id: str, library: str, token: str) -> str:
    """Trouve le drive correspondant à la bibliothèque (gère noms FR/EN)."""
    drives = graph_get_all(f"/sites/{site_id}/drives", token)
    lib_lower = library.lower()
    for drive in drives:
        if drive["name"].lower() in LIBRARY_ALIASES or drive["name"].lower() == lib_lower:
            return drive["id"]
    # Fallback : premier drive disponible
    if drives:
        return drives[0]["id"]
    raise ValueError(f"Bibliothèque '{library}' introuvable. Disponibles : {[d['name'] for d in drives]}")


def get_list_id(site_id: str, library: str, token: str) -> str:
    """Trouve la liste SharePoint correspondant à la bibliothèque."""
    lists = graph_get_all(f"/sites/{site_id}/lists", token)
    lib_lower = library.lower()
    for lst in lists:
        if lst["displayName"].lower() in LIBRARY_ALIASES or lst["displayName"].lower() == lib_lower:
            return lst["id"]
    raise ValueError(f"Liste '{library}' introuvable. Disponibles : {[l['displayName'] for l in lists]}")


def get_column_map(site_id: str, list_id: str, token: str) -> dict[str, str]:
    """Retourne {displayName: internalName} pour toutes les colonnes."""
    cols = graph_get_all(f"/sites/{site_id}/lists/{list_id}/columns", token)
    return {c["displayName"]: c["name"] for c in cols}


def build_select(col_map: dict[str, str]) -> tuple[str, list[str]]:
    """Construit le $select Graph et retourne les colonnes introuvables."""
    internal, missing = [], []
    for display in TARGET_COLUMNS:
        name = col_map.get(display)
        if name:
            internal.append(name)
        else:
            missing.append(display)
    select = ",".join(["FileLeafRef"] + internal)
    return select, missing


def extract_row(item_name: str, fields: dict, col_map: dict[str, str]) -> dict:
    """Extrait les valeurs cibles depuis les fields d'un item Graph."""
    row: dict = {"fileName": item_name}
    for display in TARGET_COLUMNS:
        internal = col_map.get(display)
        row[display] = fields.get(internal) if internal else "COLONNE_INTROUVABLE"
    return row


# ── MCP Server ─────────────────────────────────────────────────────────────────

mcp = FastMCP("sharepoint_mcp")


# ── Input models ───────────────────────────────────────────────────────────────

class FolderInput(BaseModel):
    subfolder: str = Field(default="BC 10 PPTX", description="Nom du sous-dossier dans la bibliothèque")
    library: str   = Field(default="Documents",   description="Nom de la bibliothèque de documents")


class FileInput(BaseModel):
    file_name: str = Field(description="Nom exact du fichier (avec extension, ex: rapport.pptx)")
    library: str   = Field(default="Documents", description="Nom de la bibliothèque de documents")


class LibraryInput(BaseModel):
    library: str = Field(default="Documents", description="Nom de la bibliothèque de documents")


# ── Tools ───────────────────────────────────────────────────────────────────────

@mcp.tool(
    name="sharepoint_get_files_columns",
    annotations={"readOnlyHint": True, "openWorldHint": False},
)
def get_files_columns(params: FolderInput) -> str:
    """
    Retourne les valeurs des colonnes personnalisées (Client, Secteur d'activité,
    Practice, Type de mission, Short description, Statut de tagging) pour tous
    les fichiers d'un sous-dossier de la bibliothèque SharePoint.

    Retourne un JSON : {"count": N, "files": [...], "missingColumns": [...]}
    """
    token   = get_token()
    site_id = get_site_id(token)
    drive_id = get_drive_id(site_id, params.library, token)
    list_id  = get_list_id(site_id, params.library, token)
    col_map  = get_column_map(site_id, list_id, token)

    select, missing = build_select(col_map)
    encoded = requests.utils.quote(params.subfolder, safe="")

    items = graph_get_all(
        f"/sites/{site_id}/drives/{drive_id}/root:/{encoded}:/children",
        token,
        params={"$expand": f"listItem($expand=fields($select={select}))", "$top": "500"},
    )

    files = []
    for item in items:
        if "file" not in item:
            continue  # ignore les dossiers
        fields = item.get("listItem", {}).get("fields", {})
        files.append(extract_row(item["name"], fields, col_map))

    return json.dumps(
        {"count": len(files), "files": files, "missingColumns": missing},
        ensure_ascii=False,
        indent=2,
    )


@mcp.tool(
    name="sharepoint_get_file_columns",
    annotations={"readOnlyHint": True, "openWorldHint": False},
)
def get_file_columns(params: FileInput) -> str:
    """
    Retourne les valeurs des colonnes personnalisées pour un fichier spécifique
    identifié par son nom exact.

    Retourne un JSON avec {fileName, Client, Secteur d'activité, ...} ou une erreur.
    """
    token   = get_token()
    site_id = get_site_id(token)
    list_id = get_list_id(site_id, params.library, token)
    col_map = get_column_map(site_id, list_id, token)

    select, _ = build_select(col_map)

    items = graph_get_all(
        f"/sites/{site_id}/lists/{list_id}/items",
        token,
        params={
            "$expand": f"fields($select={select})",
            "$filter": f"fields/FileLeafRef eq '{params.file_name}'",
        },
    )

    if not items:
        return json.dumps(
            {"error": f"Fichier '{params.file_name}' introuvable dans '{params.library}'"},
            ensure_ascii=False,
        )

    fields = items[0].get("fields", {})
    row = extract_row(fields.get("FileLeafRef", params.file_name), fields, col_map)
    return json.dumps(row, ensure_ascii=False, indent=2)


@mcp.tool(
    name="sharepoint_list_columns",
    annotations={"readOnlyHint": True, "openWorldHint": False},
)
def list_columns(params: LibraryInput) -> str:
    """
    Liste toutes les colonnes disponibles dans la bibliothèque (nom d'affichage +
    nom interne Graph). Utile pour déboguer les noms de colonnes personnalisées.

    Retourne un JSON trié par displayName.
    """
    token   = get_token()
    site_id = get_site_id(token)
    list_id = get_list_id(site_id, params.library, token)
    col_map = get_column_map(site_id, list_id, token)

    cols = sorted(
        [{"displayName": k, "internalName": v} for k, v in col_map.items()],
        key=lambda x: x["displayName"],
    )
    return json.dumps(cols, ensure_ascii=False, indent=2)


# ── Entrée ─────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    mcp.run(transport="stdio")
