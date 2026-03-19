import requests
import json
import os
import subprocess
from datetime import datetime

# ============================================================
# CONFIGURACOES
# ============================================================
TOKEN = "EAA3VswJzh00BQxZCGZCe1RSqMKRBo7wXgUtnUjEt0EcWQI4Dv1g1o6Mbep2uRDNNfcBaamZAM8GiG510RUnaGd5F0uZA3NS37eSm1IQcOSfxbp4Car7ZCt60mZAIOXwtwSyUATL4yJhmVhimsgpeMhx7ixSup6e1gv81g1T2SMlslQ021mKvrZAfFkrYoogQmL8r2jCmlei04zE5XsKBvuYibMyzDai9rSB3gK6TX0ZD"
ACCOUNT_ID = "357794637346051"
REPO_DIR = r"C:\Users\valianty\ecohub-ads"
# ============================================================

def log(msg):
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}")

def buscar_campanhas_e_ads():
    log("Buscando campanhas e anuncios ativos...")
    url = f"https://graph.facebook.com/v19.0/act_{ACCOUNT_ID}/ads"
    params = {
        "access_token": TOKEN,
        "fields": "id,name,status,campaign{id,name,status,objective},creative{id,image_url,thumbnail_url,effective_object_story_id,object_story_id}",
        "limit": 50
    }
    r = requests.get(url, params=params)
    ads = r.json().get("data", [])

    ativos = []
    for a in ads:
        camp = a.get("campaign", {})
        if a["status"] == "ACTIVE" and camp.get("status") == "ACTIVE":
            creative = a.get("creative", {})
            creative_id = creative.get("id", "")
            image = creative.get("image_url") or creative.get("thumbnail_url") or ""
            story_id = creative.get("effective_object_story_id") or creative.get("object_story_id") or ""

            if creative_id and (not image or not story_id):
                r2 = requests.get(
                    f"https://graph.facebook.com/v19.0/{creative_id}",
                    params={"access_token": TOKEN, "fields": "image_url,thumbnail_url,effective_object_story_id,object_story_id"}
                )
                c = r2.json()
                image = image or c.get("image_url") or c.get("thumbnail_url") or ""
                story_id = story_id or c.get("effective_object_story_id") or c.get("object_story_id") or ""

            link = ""
            if story_id and "_" in story_id:
                parts = story_id.split("_")
                link = f"https://www.facebook.com/{parts[0]}/posts/{parts[1]}"

            ativos.append({
                "id": a["id"],
                "name": a["name"],
                "campaign_id": camp.get("id", ""),
                "campaign_name": camp.get("name", ""),
                "campaign_objective": camp.get("objective", ""),
                "image_url": image,
                "link": link
            })

    log(f"{len(ativos)} anuncios ativos encontrados")
    return ativos

def baixar_imagens(ads):
    img_dir = os.path.join(REPO_DIR, "imagens")
    os.makedirs(img_dir, exist_ok=True)
    for ad in ads:
        if not ad["image_url"]:
            continue
        filepath = os.path.join(img_dir, f"{ad['id']}.jpg")
        try:
            r = requests.get(ad["image_url"], timeout=10)
            if r.status_code == 200:
                with open(filepath, "wb") as f:
                    f.write(r.content)
        except:
            pass

def gerar_html(ads):
    log("Gerando HTML...")

    campanhas = {}
    for ad in ads:
        cid = ad["campaign_id"]
        if cid not in campanhas:
            campanhas[cid] = {
                "id": cid,
                "name": ad["campaign_name"],
                "objective": ad["campaign_objective"],
                "ads": []
            }
        campanhas[cid]["ads"].append(ad)

    agora = datetime.now().strftime("%d/%m/%Y às %H:%M")
    total_camps = len(campanhas)
    total_ads = len(ads)
    camps_json = json.dumps(list(campanhas.values()), ensure_ascii=False)

    html = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta http-equiv="refresh" content="900">
<title>EcoHub — Anúncios Ativos</title>
<link href="https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=DM+Sans:wght@300;400;500&display=swap" rel="stylesheet">
<style>
  :root {{
    --bg: #0c0c0e; --surface: #141417; --surface2: #1c1c21;
    --border: #2a2a32; --accent: #6c63ff; --green: #22c55e;
    --text: #e8e8f0; --text-muted: #888899; --card-bg: #18181d;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: 'DM Sans', sans-serif; background: var(--bg); color: var(--text); min-height: 100vh; }}
  .header {{
    background: linear-gradient(135deg, #0c0c0e 0%, #141428 100%);
    border-bottom: 1px solid var(--border);
    padding: 20px 32px; display: flex; align-items: center;
    justify-content: space-between; position: sticky; top: 0; z-index: 100;
  }}
  .logo {{ font-family: 'Syne', sans-serif; font-size: 22px; font-weight: 800;
    background: linear-gradient(135deg, #6c63ff, #a78bfa);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent; }}
  .client-name {{ font-size: 13px; color: var(--text-muted); font-weight: 500; text-transform: uppercase; }}
  .header-stats {{ display: flex; gap: 16px; align-items: center; }}
  .stat-pill {{ display: flex; align-items: center; gap: 8px; background: var(--surface2);
    border: 1px solid var(--border); border-radius: 100px; padding: 6px 14px; font-size: 12px; font-weight: 500; }}
  .stat-dot {{ width: 6px; height: 6px; border-radius: 50%; background: var(--green); box-shadow: 0 0 6px var(--green); }}
  .updated {{ font-size: 11px; color: var(--text-muted); }}
  .main {{ max-width: 1400px; margin: 0 auto; padding: 32px 24px; }}
  .section-title {{ font-family: 'Syne', sans-serif; font-size: 11px; font-weight: 700;
    letter-spacing: 0.15em; text-transform: uppercase; color: var(--text-muted);
    margin-bottom: 16px; display: flex; align-items: center; gap: 10px; }}
  .section-title::after {{ content: ''; flex: 1; height: 1px; background: var(--border); }}
  .campaign-card {{ background: var(--surface); border: 1px solid var(--border);
    border-radius: 16px; margin-bottom: 16px; overflow: hidden; transition: border-color 0.2s; }}
  .campaign-card:hover {{ border-color: #3a3a4a; }}
  .campaign-header {{ display: flex; align-items: center; gap: 16px; padding: 20px 24px;
    cursor: pointer; user-select: none; transition: background 0.15s; }}
  .campaign-header:hover {{ background: rgba(108,99,255,0.04); }}
  .campaign-icon {{ width: 40px; height: 40px; border-radius: 10px;
    background: linear-gradient(135deg, #6c63ff22, #6c63ff44);
    border: 1px solid #6c63ff44; display: flex; align-items: center; justify-content: center; font-size: 18px; flex-shrink: 0; }}
  .campaign-info {{ flex: 1; min-width: 0; }}
  .campaign-name {{ font-family: 'Syne', sans-serif; font-size: 14px; font-weight: 700;
    color: var(--text); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; margin-bottom: 4px; }}
  .campaign-meta {{ display: flex; gap: 10px; align-items: center; flex-wrap: wrap; }}
  .badge {{ font-size: 10px; font-weight: 600; padding: 2px 8px; border-radius: 100px; text-transform: uppercase; }}
  .badge-active {{ background: #22c55e22; color: #22c55e; border: 1px solid #22c55e44; }}
  .badge-obj {{ background: #6c63ff22; color: #a78bfa; border: 1px solid #6c63ff33; font-size: 10px; padding: 2px 8px; border-radius: 100px; }}
  .campaign-count {{ font-size: 12px; color: var(--text-muted); flex-shrink: 0; }}
  .campaign-arrow {{ color: var(--text-muted); transition: transform 0.3s; font-size: 18px; flex-shrink: 0; }}
  .campaign-arrow.open {{ transform: rotate(180deg); }}
  .campaign-body {{ display: none; border-top: 1px solid var(--border); padding: 24px; }}
  .campaign-body.open {{ display: block; animation: fadeIn 0.2s ease; }}
  @keyframes fadeIn {{ from {{ opacity: 0; transform: translateY(-4px); }} to {{ opacity: 1; transform: translateY(0); }} }}
  .ads-label {{ font-family: 'Syne', sans-serif; font-size: 10px; font-weight: 700;
    letter-spacing: 0.12em; text-transform: uppercase; color: var(--text-muted); margin-bottom: 14px; }}
  .ads-grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(180px, 1fr)); gap: 12px; }}
  .ad-card {{ background: var(--card-bg); border: 1px solid var(--border); border-radius: 12px;
    overflow: hidden; transition: transform 0.2s, border-color 0.2s, box-shadow 0.2s;
    display: flex; flex-direction: column; }}
  .ad-card:hover {{ transform: translateY(-2px); border-color: #3a3a50; box-shadow: 0 8px 24px rgba(0,0,0,0.4); }}
  .ad-thumb {{ position: relative; width: 100%; aspect-ratio: 1/1; background: var(--surface2); overflow: hidden; }}
  .ad-thumb img {{ width: 100%; height: 100%; object-fit: cover; display: block; transition: transform 0.3s; }}
  .ad-card:hover .ad-thumb img {{ transform: scale(1.04); }}
  .ad-thumb-placeholder {{ width: 100%; height: 100%; display: flex; align-items: center; justify-content: center; color: var(--text-muted); font-size: 28px; }}
  .ad-info {{ padding: 10px 12px 8px; flex: 1; }}
  .ad-name {{ font-size: 11px; font-weight: 500; color: var(--text); line-height: 1.4; margin-bottom: 6px;
    display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }}
  .btn-ver {{ display: flex; align-items: center; justify-content: center; gap: 6px;
    margin: 0 12px 12px; padding: 7px 10px;
    background: rgba(108,99,255,0.1); border: 1px solid rgba(108,99,255,0.3);
    border-radius: 8px; color: #a78bfa; font-size: 10px; font-weight: 700;
    text-decoration: none; transition: all 0.2s ease; letter-spacing: 0.3px; }}
  .btn-ver:hover {{ background: rgba(108,99,255,0.25); }}
  .btn-ver svg {{ width: 12px; height: 12px; fill: #a78bfa; flex-shrink: 0; }}
  .footer {{ text-align: center; padding: 32px; color: var(--text-muted); font-size: 12px;
    border-top: 1px solid var(--border); margin-top: 48px; }}
  @media (max-width: 600px) {{
    .header {{ padding: 16px; flex-wrap: wrap; gap: 12px; }}
    .header-stats {{ display: none; }}
    .ads-grid {{ grid-template-columns: repeat(auto-fill, minmax(130px, 1fr)); }}
  }}
</style>
</head>
<body>
<div class="header">
  <div>
    <div class="logo">EcoHub</div>
    <div class="client-name">Conta #{ACCOUNT_ID} — Meta Ads</div>
  </div>
  <div class="header-stats">
    <div class="stat-pill"><span class="stat-dot"></span> {total_camps} campanhas ativas</div>
    <div class="stat-pill"><span style="width:6px;height:6px;border-radius:50%;background:#6c63ff;box-shadow:0 0 6px #6c63ff;display:inline-block"></span> {total_ads} criativos ativos</div>
    <div class="updated">Atualizado: {agora}</div>
  </div>
</div>
<div class="main">
  <div class="section-title">Campanhas ativas</div>
  <div id="container"></div>
</div>
<div class="footer">EcoHub · Atualizado automaticamente a cada 15 minutos · {agora}</div>
<script>
const CAMPS = {camps_json};
const ICONS = ['🎯','📣','🔥','⚡','💡','🚀','🎪'];
const OBJ = {{'LINK_CLICKS':'Cliques no link','OUTCOME_TRAFFIC':'Tráfego','OUTCOME_AWARENESS':'Alcance','OUTCOME_ENGAGEMENT':'Engajamento','OUTCOME_LEADS':'Leads','OUTCOME_SALES':'Vendas'}};

CAMPS.forEach((camp, idx) => {{
  const obj = OBJ[camp.objective] || camp.objective;
  const icon = ICONS[idx % ICONS.length];
  const adsHTML = camp.ads.length === 0
    ? '<div style="padding:24px;text-align:center;color:#888899">🖼️ Nenhum criativo</div>'
    : camp.ads.map(ad => `
        <div class="ad-card">
          <div class="ad-thumb">
            <img src="imagens/${{ad.id}}.jpg" alt="${{ad.name}}" onerror="this.parentNode.innerHTML='<div class=\\'ad-thumb-placeholder\\'>🖼️</div>'">
          </div>
          <div class="ad-info">
            <div class="ad-name">${{ad.name}}</div>
          </div>
          ${{ad.link ? `<a class="btn-ver" href="${{ad.link}}" target="_blank"><svg viewBox="0 0 24 24"><path d="M19 19H5V5h7V3H5a2 2 0 00-2 2v14a2 2 0 002 2h14a2 2 0 002-2v-7h-2v7zM14 3v2h3.59l-9.83 9.83 1.41 1.41L19 6.41V10h2V3h-7z"/></svg>Ver no Facebook</a>` : ''}}
        </div>`).join('');

  const el = document.createElement('div');
  el.className = 'campaign-card';
  el.innerHTML = `
    <div class="campaign-header" onclick="toggle(${{idx}})">
      <div class="campaign-icon">${{icon}}</div>
      <div class="campaign-info">
        <div class="campaign-name">${{camp.name}}</div>
        <div class="campaign-meta">
          <span class="badge badge-active">Ativo</span>
          <span class="badge-obj">${{obj}}</span>
        </div>
      </div>
      <div class="campaign-count">${{camp.ads.length}} criativo${{camp.ads.length !== 1 ? 's' : ''}}</div>
      <div class="campaign-arrow" id="arrow-${{idx}}">⌄</div>
    </div>
    <div class="campaign-body" id="body-${{idx}}">
      <div class="ads-label">Criativos ativos</div>
      <div class="ads-grid">${{adsHTML}}</div>
    </div>`;
  document.getElementById('container').appendChild(el);
}});

function toggle(idx) {{
  document.getElementById('body-' + idx).classList.toggle('open');
  document.getElementById('arrow-' + idx).classList.toggle('open');
}}
</script>
</body>
</html>"""

    output = os.path.join(REPO_DIR, "index.html")
    with open(output, "w", encoding="utf-8") as f:
        f.write(html)
    log("HTML gerado: index.html")

def publicar_github():
    log("Publicando no GitHub...")
    cmds = [
        ["git", "-C", REPO_DIR, "add", "."],
        ["git", "-C", REPO_DIR, "commit", "-m", f"Atualizacao {datetime.now().strftime('%d/%m/%Y %H:%M')}"],
        ["git", "-C", REPO_DIR, "push"]
    ]
    for cmd in cmds:
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0 and "nothing to commit" not in result.stdout:
            log(f"Aviso: {result.stderr.strip()}")
    log("Publicado no GitHub!")

def main():
    log("=" * 45)
    log("ECOHUB — ATUALIZACAO AUTOMATICA")
    log("=" * 45)
    ads = buscar_campanhas_e_ads()
    if not ads:
        log("Nenhum anuncio ativo encontrado.")
        return
    baixar_imagens(ads)
    gerar_html(ads)
    publicar_github()
    log("HUB atualizado com sucesso!")
    log("Acesse: https://jonatanecodigital-eng.github.io/ecohub-ads")

if __name__ == "__main__":
    main()
