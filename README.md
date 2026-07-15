# 🔷 MCP SharePoint — Lecteur de colonnes personnalisées

[![Python 3.x](https://img.shields.io/badge/python-3.x-blue.svg)](https://www.python.org/)
[![MCP](https://img.shields.io/badge/protocol-MCP-green.svg)](https://modelcontextprotocol.io/)
[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Un serveur **Model Context Protocol (MCP)** qui expose les métadonnées de fichiers SharePoint via une API structurée. Connectez vos agents IA (Claude, Copilot Studio, etc.) directement à SharePoint pour lire les colonnes personnalisées sans manipulation manuelle.

## ✨ Fonctionnalités principales

- 📄 **Récupération de colonnes personnalisées** pour tous les fichiers d'un dossier
- 🔍 **Recherche par fichier spécifique** avec métadonnées complètes
- 📋 **Énumération des colonnes** disponibles (utile pour debugging)
- 🔐 **Authentification MSAL** (Device Code Flow — pas besoin d'app registration pour REST API)
- 🚀 **Trois modes d'exécution** :
  - **Mode démo** : données fictives (zéro authentification)
  - **Mode stdio** : intégration MCP native
  - **Mode HTTP/SSE** : déploiement serveur (Render, Heroku)

---

## 📦 Installation

### Prérequis
- Python 3.8+
- pip

### Étapes

```bash
# Cloner le repository
git clone https://github.com/Aliseequa1/mcp-sharepoint.git
cd mcp-sharepoint

# Installer les dépendances
pip install -r requirements.txt
```

### Configuration d'environnement

Créer un fichier `.env` à la racine du projet :

```bash
# Pour Microsoft Graph API (server.py)
SHAREPOINT_TENANT_ID=helpline.onmicrosoft.com
SHAREPOINT_CLIENT_ID=your_client_id_here

# Pour SharePoint REST API (server_rest.py) — CLIENT_ID est optionnel
# Laissez vide pour utiliser l'app publique Microsoft par défaut
```

> **Note** : Si vous utilisez `server_rest.py`, aucune inscription Azure n'est requise — l'app Microsoft publique suffit.

---

## 🚀 Démarrage rapide

### 1️⃣ Mode démo (aucune authentification)

Parfait pour explorer sans SharePoint réel :

```bash
# Voir les données fictives
python demo.py

# Générer une page HTML de visualisation
python visualiser.py
```

**Résultat** : Page HTML s'ouvre automatiquement avec un tableau de 6 fichiers fictifs.

---

### 2️⃣ Mode stdio (intégration MCP native)

Pour utiliser avec Claude Desktop, Copilot, etc. :

```bash
# Option A : Via Microsoft Graph API (consentement d'admin)
python server.py

# Option B : Via SharePoint REST API (consentement utilisateur)
python server_rest.py

# À la première exécution, on vous demande de saisir un code utilisateur
# https://microsoft.com/devicelogin
# → Entrez le code → Autorisez → Retour au terminal avec un token
```

Le serveur reste en attente de connexions MCP sur stdin/stdout.

---

### 3️⃣ Mode serveur HTTP (déploiement)

Pour déployer sur Render/Heroku :

```bash
# Démarrage local
PORT=8000 python launch_sse_mock.py

# Endpoints disponibles :
#   GET /          → Health check
#   GET /health    → {"status": "ok", "service": "MCP SharePoint"}
#   GET /sse       → Transport MCP via Server-Sent Events
```

Accédez à `http://localhost:8000/health` pour vérifier.

---

## 📖 Utilisation

### Appel direct (mode démo)

```python
from test_mock import get_files_columns, FileInput, FolderInput

# Récupérer tous les fichiers d'un sous-dossier
result = get_files_columns(FolderInput(
    subfolder="BC 10 PPTX",
    library="Documents"
))

# Récupérer un fichier spécifique
result = get_file_columns(FileInput(
    file_name="BC_Retail_Strategie_2024.pptx",
    library="Documents"
))
```

### Via MCP (avec Copilot Studio, Claude, etc.)

Le serveur expose **3 outils MCP** :

#### 1. `sharepoint_get_files_columns`
Récupère les colonnes personnalisées pour **tous** les fichiers d'un sous-dossier.

**Paramètres** :
- `subfolder` (str, défaut: "BC 10 PPTX") — Nom du sous-dossier
- `library` (str, défaut: "Documents") — Bibliothèque SharePoint

**Retour** :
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

---

#### 2. `sharepoint_get_file_columns`
Récupère les colonnes pour **UN fichier spécifique**.

**Paramètres** :
- `file_name` (str) — Nom exact du fichier (avec extension)
- `library` (str, défaut: "Documents") — Bibliothèque

**Retour** :
```json
{
  "fileName": "BC_Retail_Strategie_2024.pptx",
  "Client": "Carrefour",
  "Secteur d'activité": "Retail & Distribution",
  ...
}
```

---

#### 3. `sharepoint_list_columns`
Liste **toutes les colonnes** disponibles dans une bibliothèque.

**Paramètres** :
- `library` (str, défaut: "Documents") — Bibliothèque

**Retour** :
```json
[
  {
    "displayName": "Client",
    "internalName": "Client"
  },
  {
    "displayName": "Secteur d'activité",
    "internalName": "Secteur_x0020_d_x0027_activit_x00e9_"
  }
]
```

---

## 🏗️ Architecture

Le projet comprend deux **implémentations serveur** + un **mode démo** :

| Fichier | API | Auth | Cas d'usage |
|---------|-----|------|-----------|
| `server.py` | Microsoft Graph | MSAL (admin consent) | Production robuste, accès complet |
| `server_rest.py` | SharePoint REST | MSAL (user consent) | Pas d'admin consent requis |
| `test_mock.py` | Données fictives | Aucune | Démo, test, développement |

Pour une vue détaillée : consulter [ARCHITECTURE.md](ARCHITECTURE.md)

---

## 🔐 Authentification

### Device Code Flow
À la première exécution, le serveur demande une authentification :

```
⚠️  To sign in, use a web browser to open the page
https://microsoft.com/devicelogin and enter the code XXXXXXXX to authenticate.
```

1. Ouvrez le lien dans un navigateur
2. Entrez le code affiché
3. Autorisez l'application
4. Revenez au terminal — le token est acquis et mis en cache

### Cache local
Le token est sauvegardé dans `.token_cache.json` pour les appels suivants (silencieux).

### Expiration
Si le token expire :
- Il est rechargé automatiquement via refresh token
- Sinon, vous êtes redirigé vers le Device Code Flow

> **Note de sécurité** : Ne committez jamais `.token_cache.json` — ajoutez-le à `.gitignore`

---

## 🌐 Colonnes cibles

Le serveur récupère toujours ces 6 colonnes personnalisées :

| Colonne | Description |
|---------|------------|
| **Client** | Nom du client du projet |
| **Secteur d'activité** | Secteur économique (Retail, Banque, Énergie, etc.) |
| **Practice** | Practice BCA (Strategy, Digital, Operations, etc.) |
| **Type de mission** | Type d'intervention (Stratégie, Transformation, etc.) |
| **Short description** | Description courte du projet |
| **Statut de tagging** | État du tagging (Taggé, En cours, Non taggé) |

Pour modifier ces colonnes, éditez `TARGET_COLUMNS` dans `server.py` ou `server_rest.py`.

---

## 📊 Données d'exemple (mode démo)

Le projet inclut 6 fichiers fictifs réalistes :

1. **BC_Retail_Strategie_2024.pptx** — Carrefour (Taggé)
2. **BC_Banque_Digital_Roadmap.pptx** — BNP Paribas (Taggé)
3. **BC_Energie_Transition_Report.pptx** — TotalEnergies (En cours)
4. **BC_Sante_Organisation_Target.pptx** — Sanofi (Non taggé)
5. **BC_Luxe_Experience_Client.pptx** — LVMH (Taggé)
6. **BC_Telecom_Ops_Excellence.pptx** — Orange (En cours)

Ces données sont définies dans `test_mock.py`.

---

## 🚢 Déploiement

### Sur Render

1. **Créer un account** sur [render.com](https://render.com)
2. **Connecter votre repository GitHub**
3. **Créer une Web Service** :
   - **Build Command** : `pip install -r requirements.txt`
   - **Start Command** : `python launch_sse_mock.py`
   - **Environment Variables** :
     ```
     SHAREPOINT_TENANT_ID=helpline.onmicrosoft.com
     SHAREPOINT_CLIENT_ID=your_client_id
     ```

4. **Deploy** → Votre serveur MCP est live !

### Sur Heroku (ancien support)

```bash
# Heroku CLI
heroku create mcp-sharepoint
heroku config:set SHAREPOINT_TENANT_ID=helpline.onmicrosoft.com
heroku config:set SHAREPOINT_CLIENT_ID=your_client_id
git push heroku main
```

---

## 🐛 Dépannage

### "Device flow échoué"
- Vérifiez `SHAREPOINT_TENANT_ID` dans `.env`
- Vérifiez votre connexion Internet
- Supprimez `.token_cache.json` et réessayez

### "Bibliothèque introuvable"
- Utilisez `sharepoint_list_columns` pour vérifier les noms exacts
- Le serveur gère les alias FR/EN — mais certains noms personnalisés peuvent ne pas être reconnus

### "Colonne introuvable"
- Exécutez `sharepoint_list_columns` pour voir tous les noms internes
- Mettez à jour `TARGET_COLUMNS` avec les vrais noms internes

### Token expiré
- Supprimez `.token_cache.json`
- Redémarrez le serveur — réauthentification requise

---

## 📚 Documentation complète

Pour une vue d'ensemble détaillée de l'architecture, des flux de requête et des points d'extensibilité :

→ Consulter **[ARCHITECTURE.md](ARCHITECTURE.md)**

---

## 🔗 Ressources

- [Model Context Protocol (MCP)](https://modelcontextprotocol.io/)
- [FastMCP Documentation](https://github.com/jlouis/fastmcp)
- [Microsoft Graph API - Sites](https://learn.microsoft.com/en-us/graph/api/drive-list)
- [SharePoint REST API](https://learn.microsoft.com/en-us/sharepoint/dev/sp-add-ins/get-to-know-the-sharepoint-rest-service)
- [MSAL Python](https://github.com/AzureAD/microsoft-authentication-library-for-python)

---

## 📝 Licence

MIT — Libre d'utilisation et de modification.

---

## 🤝 Contribution

Les pull requests sont bienvenues ! N'hésitez pas à :
- Signaler des bugs
- Proposer des améliorations
- Ajouter des colonnes ou des outils MCP

---

## ⚡ Cas d'usage

- **Copilot Studio** : Intégrer les métadonnées SharePoint dans les workflows
- **Claude** : Interroger les fichiers SharePoint pour l'analyse de projets
- **Automatisation** : Récupérer automatiquement les statuts de tagging
- **Visualisation** : Générer des rapports HTML des fichiers et leurs métadonnées
- **Debug** : Vérifier rapidement les noms internes des colonnes SharePoint

---

## 👨‍💻 Auteur

**Aliseequa1** — [GitHub Profile](https://github.com/Aliseequa1)

Créé en mai 2026 pour Helpline BCA.

---

**Questions ?** Consultez [ARCHITECTURE.md](ARCHITECTURE.md) ou ouvrez une issue ! 🚀
