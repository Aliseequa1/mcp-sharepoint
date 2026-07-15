# 🏗️ Architecture du Projet MCP SharePoint

## Vue d'ensemble

**MCP SharePoint** est un serveur [Model Context Protocol (MCP)](https://modelcontextprotocol.io/) qui expose les données de colonnes personnalisées SharePoint via une API structurée. Il permet à des clients IA (Copilot Studio, Claude, etc.) d'interroger et de récupérer des métadonnées de fichiers dans SharePoint sans manipulation directe du protocole d'authentification Microsoft.

### Cas d'usage
- Lecture des colonnes personnalisées (Client, Secteur d'activité, Practice, Type de mission, Description, Statut de tagging) pour les fichiers SharePoint
- Récupération en masse ou par fichier spécifique
- Énumération des colonnes disponibles pour debugging

---

## Stack technique

| Composant | Version/Tech |
|-----------|-------------|
| **Langage** | Python 3.x |
| **Framework MCP** | `mcp[cli]` + FastMCP |
| **Auth Microsoft** | MSAL (Microsoft Authentication Library) |
| **APIs** | Microsoft Graph (serveur.py) / SharePoint REST (server_rest.py) |
| **Transport** | stdio (MCP natif) ou HTTP/SSE (serveur_rest.py) |
| **Web/Server** | Starlette + Uvicorn |
| **Dépendances** | requests, python-dotenv |

---

## Structure du projet

```
.
├── server.py                  # Serveur MCP principal (Microsoft Graph API)
├── server_rest.py            # Variante sans admin consent (SharePoint REST API)
├── test_mock.py              # Mode démo — données fictives, zéro auth requise
├── demo.py                   # Exemple d'appel direct aux outils MCP
├── visualiser.py             # Génère une page HTML de visualisation
├── launch_sse_mock.py        # Démarrage serveur DEMO pour Render (HTTP/SSE)
├── requirements.txt          # Dépendances Python
├── Procfile                  # Heroku/Render: point d'entrée web
├── ARCHITECTURE.md           # Ce fichier
└── .env (exemple)            # Env variables (SHAREPOINT_TENANT_ID, SHAREPOINT_CLIENT_ID)
```

---

## Composants principaux

### 1. **server.py** — Serveur MCP complet via Microsoft Graph API
- **Authentification** : MSAL + Device Code Flow (consentement d'admin requis)
- **Scope** : `https://graph.microsoft.com/Sites.Read.All`
- **Point d'entrée** : `mcp.run(transport="stdio")`
- **Transport MCP** : stdio (sortie JSON-RPC)

#### Fonctions clés :
- `get_token()` — Récupère un access token valide (avec cache local `.token_cache.json`)
- `get_site_id(token)` — Résout l'ID site SharePoint depuis le host/path
- `get_drive_id(site_id, library, token)` — Trouve le drive (gère alias FR/EN)
- `get_list_id(site_id, library, token)` — Résout l'ID de la liste SharePoint
- `get_column_map(site_id, list_id, token)` — Mappe displayName → internalName pour les colonnes
- `graph_get_all(path, token)` — Pagination Microsoft Graph (`@odata.nextLink`)

#### Outils MCP exposés :
1. **sharepoint_get_files_columns** — Retourne les colonnes pour tous les fichiers d'un sous-dossier
2. **sharepoint_get_file_columns** — Retourne les colonnes pour UN fichier spécifique
3. **sharepoint_list_columns** — Liste toutes les colonnes avec leurs noms internes

---

### 2. **server_rest.py** — Variante avec SharePoint REST API (sans admin consent)
- **Authentification** : MSAL + Public Client (consentement utilisateur uniquement)
- **Scope** : `https://<tenant>.sharepoint.com/AllSites.Read`
- **Client ID** : App Microsoft publique (`d3590ed6-52b3-4102-aeff-aad2292ab01c`) — aucune registration requise
- **API** : SharePoint REST native (`/_api/*`)

#### Différences clés vs server.py :
- No need for Azure app registration
- Uses SharePoint REST API directly (`/web/lists/...`)
- Pagination: `odata.nextLink` au lieu de `@odata.nextLink`
- Pas de consentement d'admin obligatoire

#### Fonctions clés :
- `sp_get(path, token)` — GET sur SharePoint REST
- `sp_get_all(path, token)` — Gère la pagination REST
- `get_field_map(library, token)` — Récupère les colonnes via `/web/lists/getbytitle(...)/fields`
- Mêmes outils MCP que server.py

---

### 3. **test_mock.py** — Mode démo (zéro authentification)
- **Données** : Données fictives réalistes (6 fichiers avec métadonnées d'exemple)
- **Pas d'API** : Retourne les données directement du code
- **Idéal pour** : Tester l'intégration, démo locale, développement
- **Format de retour** : JSON identique à server.py et server_rest.py

#### Données mockées :
- 6 fichiers fictifs (Carrefour, BNP Paribas, TotalEnergies, Sanofi, LVMH, Orange)
- Colonnes : Client, Secteur d'activité, Practice, Type de mission, Short description, Statut de tagging
- Statuts de tagging : "Taggé", "En cours", "Non taggé"

#### Utilisation :
```python
from test_mock import get_files_columns, FolderInput
result = get_files_columns(FolderInput(subfolder="BC 10 PPTX", library="Documents"))
```

---

### 4. **demo.py** — Exemple d'utilisation des outils
- Importe les outils depuis `test_mock.py`
- Appelle les 3 outils MCP directement
- Affiche les résultats en JSON formaté
- Point d'entrée : `python demo.py`

#### Démontre :
1. Récupération des fichiers d'un sous-dossier
2. Récupération d'un fichier spécifique (existant + inexistant)
3. Liste de toutes les colonnes

---

### 5. **visualiser.py** — Génération HTML de visualisation
- Récupère les données de `test_mock.py`
- Génère une page HTML stylisée (design Fluent Microsoft)
- Ouvre automatiquement dans le navigateur (`webbrowser.open()`)
- Point d'entrée : `python visualiser.py`

#### Affiche :
- Statistiques : Total fichiers, Taggés, En cours, Non taggés
- Tableau avec lien direct SharePoint pour chaque fichier
- Badges de statut colorés
- Info sur les 3 outils MCP disponibles

---

### 6. **launch_sse_mock.py** — Serveur HTTP pour déploiement (Render/Heroku)
- **Framework** : Starlette + Uvicorn
- **Endpoints** :
  - `GET /` → Health check
  - `GET /health` → Status JSON
  - `GET /sse` → Transport MCP SSE (Server-Sent Events)
- **Port** : Lisible depuis env `PORT` (défaut: 8000)
- **Transport MCP** : SSE (HTTP long-polling)

#### Use case :
Déployer le serveur MCP sur Render/Heroku pour l'intégrer avec Copilot Studio qui se connecte via HTTP/SSE

---

## Flux de requête complet

### Cas 1 : Appel direct (stdio/local)
```
Client MCP (Claude, Copilot)
    ↓
   JSON-RPC sur stdin/stdout
    ↓
server.py ou server_rest.py
    ↓ (MSAL Device Flow)
Microsoft Identity / SharePoint
    ↓
Retour JSON (fichiers + colonnes)
```

### Cas 2 : Via HTTP/SSE (serveur déployé)
```
Copilot Studio
    ↓
HTTP GET /sse (SSE connection)
    ↓
launch_sse_mock.py → Starlette → FastMCP
    ↓
test_mock.py OU server.py OU server_rest.py
    ↓
Server-Sent Events JSON
```

---

## Configuration requise

### Variables d'environnement (.env)
```bash
# Pour Microsoft Graph API (server.py)
SHAREPOINT_TENANT_ID=helpline.onmicrosoft.com
SHAREPOINT_CLIENT_ID=<client_id_from_azure>

# Pour SharePoint REST (server_rest.py) — CLIENT_ID est optionnel (app publique Microsoft par défaut)
# SHAREPOINT_CLIENT_ID=d3590ed6-52b3-4102-aeff-aad2292ab01c  # Défaut
```

### Authentification
- **First run** : Affiche un code utilisateur à saisir sur https://microsoft.com/devicelogin
- **Cache** : Token sauvegardé dans `.token_cache.json` pour appels silencieux ultérieurs
- **Expiration** : Token rechargé automatiquement via refresh token

---

## Format des données

### Input Models (Pydantic)
```python
class FolderInput:
    subfolder: str  # "BC 10 PPTX"
    library: str    # "Documents"

class FileInput:
    file_name: str  # "BC_Retail_Strategie_2024.pptx"
    library: str    # "Documents"

class LibraryInput:
    library: str    # "Documents"
```

### Output Format (JSON)
#### sharepoint_get_files_columns
```json
{
  "count": 6,
  "files": [
    {
      "fileName": "BC_Retail_Strategie_2024.pptx",
      "fileUrl": "https://helpline.sharepoint.com/...",
      "Client": "Carrefour",
      "Secteur d'activité": "Retail & Distribution",
      "Practice": "Strategy & Transformation",
      "Type de mission": "Stratégie",
      "Short description": "Redéfinition du modèle commercial omnicanal",
      "Statut de tagging": "Taggé"
    }
  ],
  "missingColumns": []
}
```

#### sharepoint_get_file_columns
```json
{
  "fileName": "BC_Retail_Strategie_2024.pptx",
  "Client": "Carrefour",
  "Secteur d'activité": "Retail & Distribution",
  ...
}
```

#### sharepoint_list_columns
```json
[
  {"displayName": "Client", "internalName": "Client"},
  {"displayName": "Secteur d'activité", "internalName": "Secteur_x0020_d_x0027_activit_x00e9_"},
  ...
]
```

---

## Comment démarrer

### Mode démo (aucune auth requise)
```bash
# Installation
pip install -r requirements.txt

# Voir les données mockées
python demo.py

# Générer une page HTML
python visualiser.py
```

### Mode production avec Microsoft Graph
```bash
# Configuration
export SHAREPOINT_TENANT_ID=helpline.onmicrosoft.com
export SHAREPOINT_CLIENT_ID=your_client_id_here

# Démarrage
python server.py
# → Affiche un code à saisir pour authentification
# → Attend les connexions MCP stdio
```

### Mode production avec SharePoint REST (pas d'admin consent)
```bash
export SHAREPOINT_TENANT_ID=helpline.onmicrosoft.com
# CLIENT_ID optionnel (défaut: app Microsoft publique)

python server_rest.py
# → Affiche un code à saisir pour authentification
# → Attend les connexions MCP stdio
```

### Mode serveur HTTP déployé
```bash
# Render / Heroku
pip install -r requirements.txt
PORT=8000 python launch_sse_mock.py
# → Serveur écoute sur :8000
# → /health accessible
# → /sse expose le endpoint MCP
```

---

## Colonnes cibles (hardcodées)
```python
TARGET_COLUMNS = [
    "Client",
    "Secteur d'activité",
    "Practice",
    "Type de mission",
    "Short description",
    "Statut de tagging",
]
```

Ces colonnes sont toujours retournées (même si vides ou "COLONNE_INTROUVABLE").

---

## Points d'extensibilité

1. **Ajouter de nouvelles colonnes** : Modifier `TARGET_COLUMNS` dans les serveurs
2. **Changer de site/bibliothèque** : Modifier `SITE_HOST`, `SITE_PATH`, `SITE_NAME`, `REST_BASE`
3. **Implémenter la sauvegarde** : Ajouter des outils d'écriture (patch/update fields)
4. **Filtrer les fichiers** : Ajouter des paramètres `$filter` Graph/REST
5. **Exporter les données** : Ajouter des outils CSV/Excel

---

## Déploiement type (Render)

```yaml
# render.yaml
services:
  - type: web
    name: mcp-sharepoint
    runtime: python
    buildCommand: "pip install -r requirements.txt"
    startCommand: "python launch_sse_mock.py"
    envVars:
      - key: SHAREPOINT_TENANT_ID
        value: helpline.onmicrosoft.com
      - key: SHAREPOINT_CLIENT_ID
        value: ${SHAREPOINT_CLIENT_ID}
```

---

## Dépannage

| Problème | Cause | Solution |
|----------|-------|----------|
| "Device flow échoué" | Pas d'accès Internet ou TENANT_ID invalide | Vérifier `.env` et connectivité |
| "Bibliothèque introuvable" | Nom alias non reconnu | Ajouter le nom à `LIBRARY_ALIASES` |
| "Colonne introuvable" | Display name ne correspond pas | Utiliser `sharepoint_list_columns` pour vérifier |
| Token expiré | Cache corrompu ou hors ligne trop longtemps | Supprimer `.token_cache.json` et se reconnecter |

---

## Références
- [Model Context Protocol (MCP)](https://modelcontextprotocol.io/)
- [FastMCP Documentation](https://github.com/jlouis/fastmcp)
- [Microsoft Graph API - Sites](https://learn.microsoft.com/en-us/graph/api/drive-list?view=graph-rest-1.0)
- [SharePoint REST API](https://learn.microsoft.com/en-us/sharepoint/dev/sp-add-ins/get-to-know-the-sharepoint-rest-service)
- [MSAL Python](https://github.com/AzureAD/microsoft-authentication-library-for-python)
