"""
MCP Server – SharePoint custom column reader (SharePoint REST API)
Variante sans admin consent : utilise l'API REST SharePoint native
avec le scope AllSites.Read (consentement utilisateur uniquement).

Client ID : app publique Microsoft Office — aucune inscription Azure requise.
"""

import json
import os
from urllib.parse import quote

import msal
import requests
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP
from pydantic import BaseModel, Field

load_dotenv()

# ── Configuration ──────────────────────────────────────────────────────────────
TENANT_ID   = os.getenv("SHAREPOINT_TENANT_ID", "helpline.onmicrosoft.com")
# App publique Microsoft — pas besoin de demander à l'IT
CLIENT_ID   = os.getenv("SHAREPOINT_CLIENT_ID", "d3590ed6-52b3-4102-aeff-aad2292ab01c")
SITE_BASE   = "https://helpline.sharepoint.com"
SITE_NAME   = "BCAuto-taggerAgentSharepoint"
REST_BASE   = f"{SITE_BASE}/sites/{SITE_NAME}/_api"
# Scope SharePoint natif — consentement utilisateur, pas besoin d'admin
SCOPES      = [f"{SITE_BASE}/AllSites.Read"]
TOKEN_CACHE = ".token_cache.json"

TARGET_COLUMNS = [
    "Client",
    "Secteur d'activité",
    "Practice",
    "Type de mission",
    "Short description",
    "Statut de tagging",
]

# ── Auth MSAL ──────────────────────────────────────────────────────────────────

def _load_cache() -> msal.SerializableTokenCache:
    cache = msal.SerializableTokenCache()
    if os.path.exists(TOKEN_CACHE):
        with open(TOKEN_CACHE) as f:
            cache.deserialize(f.read())
    return cache


def _save_cache(cache: msal.SerializableTokenCache) -> None:
    if cache.has_state_changed:
        with open(TOKEN_CACHE, "w") as f:
            f.write(cache.serialize())


def get_token() -> str:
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
        flow = app.initiate_device_flow(scopes=SCOPES)
        if "user_code" not in flow:
            raise RuntimeError(f"Device flow échoué : {flow}")
        print("\n" + flow["message"] + "\n", flush=True)
        result = app.acquire_token_by_device_flow(flow)
    _save_cache(cache)
    if "access_token" not in result:
        raise RuntimeError(f"Auth échouée : {result.get('error_description', result)}")
    return result["access_token"]


# ── Client REST SharePoint ─────────────────────────────────────────────────────

def sp_get(path: str, token: str, params: dict | None = None) -> dict:
    resp = requests.get(
        f"{REST_BASE}{path}",
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/json;odata=nometadata",
        },
        params=params,
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()


def sp_get_all(path: str, token: str, params: dict | None = None) -> list:
    """Gère la pagination SharePoint REST (__next)."""
    data   = sp_get(path, token, params)
    items  = data.get("value", [])
    while next_url := data.get("odata.nextLink") or data.get("@odata.nextLink"):
        resp = requests.get(
            next_url,
            headers={"Authorization": f"Bearer {token}", "Accept": "application/json;odata=nometadata"},
            timeout=30,
        )
        resp.raise_for_status()
        data = resp.json()
        items.extend(data.get("value", []))
    return items


# ── Résolution des noms de colonnes ───────────────────────────────────────────

def get_field_map(library: str, token: str) -> dict[str, str]:
    """Retourne {displayName: internalName} depuis l'API REST SharePoint."""
    fields = sp_get_all(
        f"/web/lists/getbytitle('{library}')/fields",
        token,
        params={"$filter": "Hidden eq false and ReadOnlyField eq false or InternalName eq 'FileLeafRef'"},
    )
    return {f["Title"]: f["InternalName"] for f in fields}


def build_select(col_map: dict[str, str]) -> tuple[str, list[str]]:
    internal, missing = ["FileLeafRef", "FileDirRef", "FileRef"], []
    for display in TARGET_COLUMNS:
        name = col_map.get(display)
        if name:
            internal.append(name)
        else:
            missing.append(display)
    return ",".join(internal), missing


def extract_row(fields: dict, col_map: dict[str, str]) -> dict:
    file_ref = fields.get("FileRef", "")
    file_url = f"https://helpline.sharepoint.com{file_ref}" if file_ref else ""
    row = {
        "fileName": fields.get("FileLeafRef", ""),
        "fileUrl":  file_url,
    }
    for display in TARGET_COLUMNS:
        internal = col_map.get(display)
        row[display] = fields.get(internal) if internal else "COLONNE_INTROUVABLE"
    return row


# ── MCP Server ─────────────────────────────────────────────────────────────────

mcp = FastMCP("sharepoint_mcp")


class FolderInput(BaseModel):
    subfolder: str = Field(default="BC 10 PPTX", description="Nom du sous-dossier")
    library: str   = Field(default="Documents",   description="Nom de la bibliothèque")


class FileInput(BaseModel):
    file_name: str = Field(description="Nom exact du fichier avec extension")
    library: str   = Field(default="Documents", description="Nom de la bibliothèque")


class LibraryInput(BaseModel):
    library: str = Field(default="Documents", description="Nom de la bibliothèque")


@mcp.tool(
    name="sharepoint_get_files_columns",
    annotations={"readOnlyHint": True, "openWorldHint": False},
)
def get_files_columns(params: FolderInput) -> str:
    """
    Retourne les valeurs des colonnes personnalisées (Client, Secteur d'activité,
    Practice, Type de mission, Short description, Statut de tagging) pour tous
    les fichiers du sous-dossier SharePoint indiqué.
    """
    token   = get_token()
    col_map = get_field_map(params.library, token)
    select, missing = build_select(col_map)

    # Chemin relatif du dossier dans le site
    folder_path = f"/sites/{SITE_NAME}/Documents partages/{params.subfolder}"

    items = sp_get_all(
        f"/web/lists/getbytitle('{params.library}')/items",
        token,
        params={
            "$select": select,
            "$filter": f"FileDirRef eq '{folder_path}'",
            "$top": 500,
        },
    )

    files = [extract_row(item, col_map) for item in items if item.get("FileLeafRef")]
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
    identifié par son nom exact (avec extension).
    """
    token   = get_token()
    col_map = get_field_map(params.library, token)
    select, _ = build_select(col_map)

    items = sp_get_all(
        f"/web/lists/getbytitle('{params.library}')/items",
        token,
        params={
            "$select": select,
            "$filter": f"FileLeafRef eq '{params.file_name}'",
        },
    )

    if not items:
        return json.dumps(
            {"error": f"'{params.file_name}' introuvable dans '{params.library}'"},
            ensure_ascii=False,
        )
    return json.dumps(extract_row(items[0], col_map), ensure_ascii=False, indent=2)


@mcp.tool(
    name="sharepoint_list_columns",
    annotations={"readOnlyHint": True, "openWorldHint": False},
)
def list_columns(params: LibraryInput) -> str:
    """
    Liste toutes les colonnes visibles de la bibliothèque (displayName + internalName).
    Utile pour vérifier les noms exacts des colonnes personnalisées.
    """
    token   = get_token()
    col_map = get_field_map(params.library, token)
    cols    = sorted(
        [{"displayName": k, "internalName": v} for k, v in col_map.items()],
        key=lambda x: x["displayName"],
    )
    return json.dumps(cols, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    mcp.run(transport="stdio")
