"""Teste de viabilidade: a Liga, a TCGCSV e a Cardtrader respondem a partir do GitHub?"""
import json, os, re, sys, time
from pathlib import Path

URLS = {
    "liga_carta_normal": "https://www.ligaonepiece.com.br/?view=cards%2Fcard&card=Boa+Hancock+%28041%29+%28OP14-041%29&tipo=1",
    "liga_carta_aa1": "https://www.ligaonepiece.com.br/?view=cards%2Fcard&card=Boa+Hancock+%28041%29%28Alternate+Art%29+%28OP14-041-AA%29&tipo=1",
    "liga_carta_aa2": "https://www.ligaonepiece.com.br/?view=cards%2Fcard&card=Boa+Hancock+%28Alternate+Art%29+%28OP14-041-AA%29&tipo=1",
    "liga_colecao_op14": "https://www.ligaonepiece.com.br/?view=cards/search&card=edid=73%20ed=OP-14",
    "liga_colecao_eb05": "https://www.ligaonepiece.com.br/?view=cards/search&card=edid=93%20ed=EB-05",
    "tcgcsv_categorias": "https://tcgcsv.com/tcgplayer/categories",
    "cardtrader_home": "https://www.cardtrader.com/en/one-piece",
}
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
OUT = Path("probe/out"); OUT.mkdir(parents=True, exist_ok=True)
BLOCK_HINTS = ["cf-challenge", "Just a moment", "cloudflare", "captcha", "Access denied", "Attention Required"]

def summarize(name, status, text, method):
    (OUT / f"{name}.{method}.html").write_text(text or "", encoding="utf-8")
    return {
        "metodo": method, "status": status, "tamanho": len(text or ""),
        "sinais_bloqueio": [h for h in BLOCK_HINTS if h.lower() in (text or "").lower()],
        "tem_OP14_041": "OP14-041" in (text or ""),
        "precos_R$": re.findall(r"R\$\s?[\d\.]+,\d{2}", text or "")[:15],
        "vars_js": sorted(set(re.findall(r"var\s+(\w*(?:card|store|edit|price|preco)\w*)\s*=", text or "", re.I)))[:20],
    }

def via_requests():
    import requests
    res = {}
    for name, url in URLS.items():
        try:
            r = requests.get(url, headers={"User-Agent": UA, "Accept-Language": "pt-BR,pt;q=0.9"}, timeout=40)
            res[name] = summarize(name, r.status_code, r.text, "requests")
        except Exception as e:
            res[name] = {"metodo": "requests", "erro": repr(e)}
        time.sleep(3)
    return res

def via_browser(names):
    from playwright.sync_api import sync_playwright
    res = {}
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(user_agent=UA, locale="pt-BR")
        for name in names:
            try:
                resp = pg.goto(URLS[name], wait_until="networkidle", timeout=60000)
                pg.wait_for_timeout(4000)
                res[name] = summarize(name, resp.status if resp else None, pg.content(), "navegador")
            except Exception as e:
                res[name] = {"metodo": "navegador", "erro": repr(e)}
            time.sleep(3)
        b.close()
    return res

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "requests"
    if mode == "requests":
        result = via_requests()
    else:
        result = via_browser([n for n in URLS if n.startswith("liga")])
    Path(f"probe/resultado_{mode}.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
