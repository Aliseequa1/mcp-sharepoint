"""
Serveur MCP de démonstration — données fictives SharePoint
Simule exactement ce que retournerait le vrai serveur connecté à SharePoint.
Aucune authentification requise.
"""

import json
from mcp.server.fastmcp import FastMCP
from pydantic import BaseModel, Field

mcp = FastMCP("bc_autotagger_sharepoint")

# ── Données fictives réalistes ─────────────────────────────────────────────────

SITE_BASE = "https://helpline.sharepoint.com/sites/BCAuto-taggerAgentSharepoint"
FOLDER    = "Documents%20partages/BC%2010%20PPTX"

MOCK_FILES = [
    {
        "fileName": "BC_Retail_Strategie_2024.pptx",
        "fileUrl": f"{SITE_BASE}/{FOLDER}/BC_Retail_Strategie_2024.pptx",
        "Client": "Carrefour",
        "Secteur d'activité": "Retail & Distribution",
        "Practice": "Strategy & Transformation",
        "Type de mission": "Stratégie",
        "Short description": "Redéfinition du modèle commercial omnicanal",
        "Statut de tagging": "Taggé",
    },
    {
        "fileName": "BC_Banque_Digital_Roadmap.pptx",
        "fileUrl": f"{SITE_BASE}/{FOLDER}/BC_Banque_Digital_Roadmap.pptx",
        "Client": "BNP Paribas",
        "Secteur d'activité": "Banque & Assurance",
        "Practice": "Digital & Innovation",
        "Type de mission": "Transformation digitale",
        "Short description": "Feuille de route digitalisation des agences",
        "Statut de tagging": "Taggé",
    },
    {
        "fileName": "BC_Energie_Transition_Report.pptx",
        "fileUrl": f"{SITE_BASE}/{FOLDER}/BC_Energie_Transition_Report.pptx",
        "Client": "TotalEnergies",
        "Secteur d'activité": "Energie & Utilities",
        "Practice": "Sustainability & ESG",
        "Type de mission": "Due Diligence",
        "Short description": "Analyse transition énergétique et impact carbone",
        "Statut de tagging": "En cours",
    },
    {
        "fileName": "BC_Sante_Organisation_Target.pptx",
        "fileUrl": f"{SITE_BASE}/{FOLDER}/BC_Sante_Organisation_Target.pptx",
        "Client": "Sanofi",
        "Secteur d'activité": "Santé & Pharma",
        "Practice": "Organization & HR",
        "Type de mission": "Organisation",
        "Short description": "Refonte organisation R&D post-fusion",
        "Statut de tagging": "Non taggé",
    },
    {
        "fileName": "BC_Luxe_Experience_Client.pptx",
        "fileUrl": f"{SITE_BASE}/{FOLDER}/BC_Luxe_Experience_Client.pptx",
        "Client": "LVMH",
        "Secteur d'activité": "Luxe & Mode",
        "Practice": "Customer Experience",
        "Type de mission": "Stratégie",
        "Short description": "Optimisation expérience client en boutique",
        "Statut de tagging": "Taggé",
    },
    {
        "fileName": "BC_Telecom_Ops_Excellence.pptx",
        "fileUrl": f"{SITE_BASE}/{FOLDER}/BC_Telecom_Ops_Excellence.pptx",
        "Client": "Orange",
        "Secteur d'activité": "Télécommunications",
        "Practice": "Operations & Performance",
        "Type de mission": "Excellence opérationnelle",
        "Short description": "Réduction des coûts opérationnels réseau",
        "Statut de tagging": "En cours",
    },
]

MOCK_COLUMNS = [
    {"displayName": "Client",               "internalName": "Client"},
    {"displayName": "Secteur d'activité",   "internalName": "Secteur_x0020_d_x0027_activit_x00e9_"},
    {"displayName": "Practice",             "internalName": "Practice"},
    {"displayName": "Type de mission",      "internalName": "Type_x0020_de_x0020_mission"},
    {"displayName": "Short description",    "internalName": "Short_x0020_description"},
    {"displayName": "Statut de tagging",    "internalName": "Statut_x0020_de_x0020_tagging"},
    {"displayName": "Titre",               "internalName": "Title"},
    {"displayName": "Modifié",             "internalName": "Modified"},
    {"displayName": "Créé",               "internalName": "Created"},
    {"displayName": "Taille du fichier",   "internalName": "File_x0020_Size"},
]

# ── Input Models ───────────────────────────────────────────────────────────────

class FolderInput(BaseModel):
    subfolder: str = Field(default="BC 10 PPTX", description="Nom du sous-dossier")
    library: str   = Field(default="Documents",   description="Nom de la bibliothèque")

class FileInput(BaseModel):
    file_name: str = Field(description="Nom exact du fichier avec extension")
    library: str   = Field(default="Documents", description="Nom de la bibliothèque")

class LibraryInput(BaseModel):
    library: str = Field(default="Documents", description="Nom de la bibliothèque")

# ── Outils MCP ─────────────────────────────────────────────────────────────────

@mcp.tool(
    name="sharepoint_get_files_columns",
    annotations={"readOnlyHint": True, "openWorldHint": False},
)
def get_files_columns(params: FolderInput) -> str:
    """
    Retourne les valeurs des colonnes personnalisées (Client, Secteur d'activité,
    Practice, Type de mission, Short description, Statut de tagging) pour tous
    les fichiers du sous-dossier SharePoint indiqué.
    [MODE DEMO — données fictives]
    """
    return json.dumps(
        {
            "source": f"SharePoint > {params.library} > {params.subfolder}",
            "count": len(MOCK_FILES),
            "files": MOCK_FILES,
            "missingColumns": [],
        },
        ensure_ascii=False,
        indent=2,
    )


@mcp.tool(
    name="sharepoint_get_file_columns",
    annotations={"readOnlyHint": True, "openWorldHint": False},
)
def get_file_columns(params: FileInput) -> str:
    """
    Retourne les valeurs des colonnes personnalisées pour un fichier spécifique.
    [MODE DEMO — données fictives]
    """
    match = next((f for f in MOCK_FILES if f["fileName"] == params.file_name), None)
    if not match:
        return json.dumps(
            {
                "error": f"'{params.file_name}' introuvable.",
                "hint": f"Fichiers disponibles : {[f['fileName'] for f in MOCK_FILES]}",
            },
            ensure_ascii=False,
            indent=2,
        )
    return json.dumps(match, ensure_ascii=False, indent=2)


@mcp.tool(
    name="sharepoint_list_columns",
    annotations={"readOnlyHint": True, "openWorldHint": False},
)
def list_columns(params: LibraryInput) -> str:
    """
    Liste toutes les colonnes disponibles dans la bibliothèque.
    [MODE DEMO — données fictives]
    """
    return json.dumps(MOCK_COLUMNS, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    mcp.run(transport="stdio")
