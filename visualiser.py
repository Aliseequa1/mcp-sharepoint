"""
Génère une page HTML de visualisation et l'ouvre dans le navigateur.
Aucune dépendance supplémentaire requise.
"""

import json
import webbrowser
import os
from test_mock import get_files_columns, FolderInput

# Récupère les données mock
data = json.loads(get_files_columns(FolderInput()))
files = data["files"]

# Couleurs par statut
STATUT_COLORS = {
    "Taggé":     ("#d4edda", "#155724"),
    "En cours":  ("#fff3cd", "#856404"),
    "Non taggé": ("#f8d7da", "#721c24"),
}

def statut_badge(statut):
    bg, color = STATUT_COLORS.get(statut, ("#e2e3e5", "#383d41"))
    return f'<span style="background:{bg};color:{color};padding:3px 10px;border-radius:12px;font-size:12px;font-weight:600">{statut}</span>'

def file_rows(files):
    rows = ""
    for f in files:
        badge = statut_badge(f["Statut de tagging"])
        url   = f.get("fileUrl", "#")
        rows += f"""
        <tr>
          <td><a href="{url}" target="_blank" style="color:#0078d4;text-decoration:none;font-weight:500">📄 {f['fileName']}</a></td>
          <td>{f['Client']}</td>
          <td>{f["Secteur d'activité"]}</td>
          <td>{f['Practice']}</td>
          <td>{f['Type de mission']}</td>
          <td style="max-width:220px;font-size:13px">{f['Short description']}</td>
          <td>{badge}</td>
        </tr>"""
    return rows

# Stats
total     = len(files)
tagge     = sum(1 for f in files if f["Statut de tagging"] == "Taggé")
en_cours  = sum(1 for f in files if f["Statut de tagging"] == "En cours")
non_tagge = sum(1 for f in files if f["Statut de tagging"] == "Non taggé")

html = f"""<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>MCP SharePoint — Démo</title>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      font-family: 'Segoe UI', sans-serif;
      background: #f3f2f1;
      color: #323130;
    }}
    header {{
      background: #0078d4;
      color: white;
      padding: 20px 36px;
      display: flex;
      align-items: center;
      gap: 14px;
    }}
    header h1 {{ font-size: 22px; font-weight: 600; }}
    header p  {{ font-size: 13px; opacity: .85; margin-top: 3px; }}
    .badge-sp {{
      background: rgba(255,255,255,0.2);
      border-radius: 6px;
      padding: 4px 10px;
      font-size: 12px;
    }}
    main {{ padding: 28px 36px; }}
    .stats {{
      display: flex;
      gap: 16px;
      margin-bottom: 24px;
      flex-wrap: wrap;
    }}
    .stat-card {{
      background: white;
      border-radius: 8px;
      padding: 16px 24px;
      min-width: 150px;
      box-shadow: 0 1px 4px rgba(0,0,0,.08);
      border-top: 4px solid #0078d4;
    }}
    .stat-card.green  {{ border-color: #107c10; }}
    .stat-card.yellow {{ border-color: #f7a823; }}
    .stat-card.red    {{ border-color: #d13438; }}
    .stat-card .num  {{ font-size: 32px; font-weight: 700; }}
    .stat-card .label{{ font-size: 13px; color: #605e5c; margin-top: 4px; }}
    .tools-info {{
      background: white;
      border-radius: 8px;
      padding: 16px 24px;
      margin-bottom: 24px;
      box-shadow: 0 1px 4px rgba(0,0,0,.08);
      display: flex;
      gap: 12px;
      flex-wrap: wrap;
      align-items: center;
    }}
    .tool-chip {{
      background: #eff6fc;
      border: 1px solid #c7e0f4;
      color: #0078d4;
      padding: 5px 14px;
      border-radius: 16px;
      font-size: 13px;
      font-weight: 500;
    }}
    .tools-info span {{ color: #605e5c; font-size: 13px; }}
    .card {{
      background: white;
      border-radius: 8px;
      box-shadow: 0 1px 4px rgba(0,0,0,.08);
      overflow: hidden;
    }}
    .card-header {{
      padding: 14px 20px;
      border-bottom: 1px solid #edebe9;
      font-weight: 600;
      font-size: 15px;
      display: flex;
      align-items: center;
      gap: 8px;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 14px;
    }}
    thead th {{
      background: #faf9f8;
      padding: 10px 16px;
      text-align: left;
      font-weight: 600;
      font-size: 12px;
      text-transform: uppercase;
      color: #605e5c;
      border-bottom: 2px solid #edebe9;
      white-space: nowrap;
    }}
    tbody td {{
      padding: 12px 16px;
      border-bottom: 1px solid #f3f2f1;
      vertical-align: middle;
    }}
    tbody tr:hover {{ background: #faf9f8; }}
    footer {{
      text-align: center;
      padding: 20px;
      font-size: 12px;
      color: #a19f9d;
    }}
  </style>
</head>
<body>

<header>
  <div style="font-size:32px">🔷</div>
  <div>
    <h1>MCP SharePoint — Lecture colonnes personnalisées</h1>
    <p>Site : BCAuto-taggerAgentSharepoint &nbsp;|&nbsp; Bibliothèque : Documents &nbsp;|&nbsp; Dossier : BC 10 PPTX &nbsp;&nbsp;
      <span class="badge-sp">MODE DÉMO</span>
    </p>
  </div>
</header>

<main>

  <!-- Stats -->
  <div class="stats">
    <div class="stat-card">
      <div class="num">{total}</div>
      <div class="label">Fichiers total</div>
    </div>
    <div class="stat-card green">
      <div class="num">{tagge}</div>
      <div class="label">Taggés</div>
    </div>
    <div class="stat-card yellow">
      <div class="num">{en_cours}</div>
      <div class="label">En cours</div>
    </div>
    <div class="stat-card red">
      <div class="num">{non_tagge}</div>
      <div class="label">Non taggés</div>
    </div>
  </div>

  <!-- Outils MCP disponibles -->
  <div class="tools-info">
    <span>🔧 Outils MCP exposés :</span>
    <span class="tool-chip">sharepoint_get_files_columns</span>
    <span class="tool-chip">sharepoint_get_file_columns</span>
    <span class="tool-chip">sharepoint_list_columns</span>
    <span style="margin-left:auto;color:#107c10;font-weight:600">✅ Serveur MCP opérationnel</span>
  </div>

  <!-- Tableau des fichiers -->
  <div class="card">
    <div class="card-header">
      📁 Fichiers &amp; métadonnées SharePoint
    </div>
    <table>
      <thead>
        <tr>
          <th>Fichier</th>
          <th>Client</th>
          <th>Secteur d'activité</th>
          <th>Practice</th>
          <th>Type de mission</th>
          <th>Short description</th>
          <th>Statut de tagging</th>
        </tr>
      </thead>
      <tbody>
        {file_rows(files)}
      </tbody>
    </table>
  </div>

</main>

<footer>Serveur MCP SharePoint · Copilot Studio · Helpline</footer>

</body>
</html>"""

# Sauvegarde et ouverture
output_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "demo.html")
with open(output_path, "w", encoding="utf-8") as f:
    f.write(html)

print(f"Page générée : {output_path}")
print("Ouverture dans le navigateur...")
webbrowser.open(f"file:///{output_path.replace(os.sep, '/')}")
