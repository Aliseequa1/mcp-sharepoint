"""
Demo MCP SharePoint — appel direct des outils, aucune dépendance externe.
"""
import json
from test_mock import get_files_columns, get_file_columns, list_columns
from test_mock import FolderInput, FileInput, LibraryInput

SEP = "=" * 65

def afficher(titre, resultat):
    print(f"\n{SEP}")
    print(f"  {titre}")
    print(SEP)
    data = json.loads(resultat)
    print(json.dumps(data, ensure_ascii=False, indent=2))

print("\n🚀 DEMO MCP SHAREPOINT — Lecture colonnes personnalisées\n")

# ── Outil 1 : Tous les fichiers du sous-dossier ───────────────────────────────
afficher(
    "OUTIL 1 : sharepoint_get_files_columns",
    get_files_columns(FolderInput(subfolder="BC 10 PPTX", library="Documents"))
)

# ── Outil 2 : Un fichier spécifique ──────────────────────────────────────────
afficher(
    "OUTIL 2 : sharepoint_get_file_columns — fichier existant",
    get_file_columns(FileInput(file_name="BC_Retail_Strategie_2024.pptx"))
)

afficher(
    "OUTIL 2 : sharepoint_get_file_columns — fichier introuvable",
    get_file_columns(FileInput(file_name="fichier_inexistant.pptx"))
)

# ── Outil 3 : Liste des colonnes ─────────────────────────────────────────────
afficher(
    "OUTIL 3 : sharepoint_list_columns",
    list_columns(LibraryInput(library="Documents"))
)

print(f"\n{SEP}")
print("  ✅ DEMO TERMINEE — 3 outils MCP opérationnels")
print(f"{SEP}\n")
