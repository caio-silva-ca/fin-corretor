#!/usr/bin/env python3
"""Leitura de conversas do Fin pela API REST do Intercom.

As simulações agora são abertas e conduzidas por sunco_sim.py (canal real, sem ID manual).
Use este script para `dump` e `transcript` com o `conversa_intercom` que o sunco_sim.py devolve.
`check`, `send` e `wait` ficam como legado, para uma conversa de teste aberta à mão.
O script fala como o contato da conversa e lê as respostas consultando a API.

Comandos:
  check  <conv_id>                        valida token e conversa; mostra contato e estado
  send   <conv_id> "<texto>" [--anexo URL ...] [--espera 180] [--ocioso 25]
                                          envia a mensagem como o cliente e espera o Fin
  wait   <conv_id> [--espera 180] [--ocioso 25]
                                          só espera (ex.: Fin mandou várias partes)
  dump   <conv_id> <arquivo.json>         salva a conversa inteira (para fontes.py)
  transcript <conv_id>                    imprime a conversa inteira, legível

Configuração: INTERCOM_TOKEN e INTERCOM_VERSION no .env da raiz do projeto.
Saída: JSON no stdout com as partes novas (horário de Brasília, autor, tipo, texto).
"""
import argparse, datetime, html, json, os, re, sys, time, urllib.error, urllib.request

API = "https://api.intercom.io"


def carregar_env():
    raiz = os.getcwd()
    caminho = os.path.join(raiz, ".env")
    if os.path.exists(caminho):
        for linha in open(caminho, encoding="utf-8"):
            linha = linha.strip()
            if linha and not linha.startswith("#") and "=" in linha:
                k, v = linha.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())
    if not os.environ.get("INTERCOM_TOKEN"):
        sys.exit("ERRO: INTERCOM_TOKEN ausente. Copie .env.example para .env e preencha.")


def req(metodo, caminho, corpo=None):
    dados = json.dumps(corpo).encode() if corpo is not None else None
    r = urllib.request.Request(API + caminho, data=dados, method=metodo, headers={
        "Authorization": f"Bearer {os.environ['INTERCOM_TOKEN']}",
        "Intercom-Version": os.environ.get("INTERCOM_VERSION", "2.14"),
        "Content-Type": "application/json",
        "Accept": "application/json",
    })
    try:
        with urllib.request.urlopen(r, timeout=60) as resp:
            return json.loads(resp.read() or b"{}")
    except urllib.error.HTTPError as e:
        sys.exit(f"ERRO HTTP {e.code} em {metodo} {caminho}: {e.read().decode()[:800]}")


def conversa(cid):
    return req("GET", f"/conversations/{cid}")


def partes(conv):
    return (conv.get("conversation_parts") or {}).get("conversation_parts") or []


def brt(ts):
    return datetime.datetime.fromtimestamp(ts - 3 * 3600, datetime.timezone.utc).strftime("%d/%m %H:%M:%S")


def texto(body):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", body or ""))).strip()


def resumo_parte(p):
    a = p.get("author") or {}
    return {
        "id": p.get("id"),
        "hora_brt": brt(p.get("created_at") or 0),
        "autor_tipo": a.get("type"),
        "autor_nome": a.get("name"),
        "ia": bool(a.get("is_ai_answer")) or a.get("type") == "bot",
        "part_type": p.get("part_type"),
        "texto": texto(p.get("body")),
        "anexos": [x.get("url") for x in (p.get("attachments") or [])],
    }


def contato(conv):
    cs = (conv.get("contacts") or {}).get("contacts") or []
    if not cs:
        sys.exit("ERRO: conversa sem contato vinculado.")
    return cs[0]["id"]


def esperar(cid, ids_antes, espera, ocioso):
    """Consulta a conversa até o Fin parar de responder.

    Para quando: (a) chegou ao menos 1 parte do Fin e passaram `ocioso` segundos sem
    parte nova; (b) houve transbordo (atribuição a time/teammate ou resposta humana);
    (c) estourou `espera` segundos. O motivo vai em `parada`.
    """
    inicio, ultima_novidade, vistos = time.time(), time.time(), set(ids_antes)
    novas, conv = [], None
    while True:
        time.sleep(5)
        conv = conversa(cid)
        for p in partes(conv):
            if p["id"] not in vistos:
                vistos.add(p["id"])
                novas.append(resumo_parte(p))
                ultima_novidade = time.time()
        tem_fin = any(n["ia"] and n["texto"] for n in novas)
        humano = any(n["autor_tipo"] == "admin" and not n["ia"] for n in novas)
        atrib = any(n["part_type"] in ("assignment", "assign_and_reopen", "default_assignment") for n in novas)
        if humano or atrib:
            parada = "transbordo"
            break
        if tem_fin and time.time() - ultima_novidade >= ocioso:
            parada = "fin_ocioso"
            break
        if time.time() - inicio >= espera:
            parada = "timeout_sem_resposta" if not tem_fin else "timeout"
            break
    return {
        "parada": parada,
        "estado": conv.get("state"),
        "partes_novas": novas,
    }


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    for nome in ("check", "transcript"):
        s = sub.add_parser(nome); s.add_argument("conv")
    s = sub.add_parser("send"); s.add_argument("conv"); s.add_argument("texto")
    s.add_argument("--anexo", action="append", default=[])
    s.add_argument("--espera", type=int, default=180); s.add_argument("--ocioso", type=int, default=25)
    s = sub.add_parser("wait"); s.add_argument("conv")
    s.add_argument("--espera", type=int, default=180); s.add_argument("--ocioso", type=int, default=25)
    s = sub.add_parser("dump"); s.add_argument("conv"); s.add_argument("arquivo")
    a = ap.parse_args()
    carregar_env()

    conv = conversa(a.conv)
    if a.cmd == "check":
        print(json.dumps({
            "id": conv.get("id"), "estado": conv.get("state"), "aberta": conv.get("open"),
            "contato": contato(conv), "admin_atribuido": conv.get("admin_assignee_id"),
            "time_atribuido": conv.get("team_assignee_id"),
            "fin_participou": (conv.get("ai_agent_participated")),
            "n_partes": len(partes(conv)),
            "ultima_parte": resumo_parte(partes(conv)[-1]) if partes(conv) else None,
        }, ensure_ascii=False, indent=2))
        return
    if a.cmd == "dump":
        json.dump(conv, open(a.arquivo, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"salvo em {a.arquivo}")
        return
    if a.cmd == "transcript":
        src = conv.get("source") or {}
        print(f"[{brt(conv.get('created_at') or 0)}] {(src.get('author') or {}).get('type')}: {texto(src.get('body'))}")
        for p in partes(conv):
            r = resumo_parte(p)
            if r["texto"] or r["part_type"] != "comment":
                quem = "FIN" if r["ia"] else r["autor_tipo"]
                print(f"[{r['hora_brt']}] {quem} ({r['part_type']}): {r['texto']}")
        return

    ids_antes = [p["id"] for p in partes(conv)]
    if a.cmd == "send":
        if conv.get("state") != "open":
            sys.exit(f"ERRO: conversa {a.conv} está '{conv.get('state')}'. Peça uma conversa de teste aberta.")
        corpo = {"message_type": "comment", "type": "user",
                 "intercom_user_id": contato(conv), "body": a.texto}
        if a.anexo:
            corpo["attachment_urls"] = a.anexo
        req("POST", f"/conversations/{a.conv}/reply", corpo)
    print(json.dumps(esperar(a.conv, ids_antes, a.espera, a.ocioso), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
