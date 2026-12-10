#!/usr/bin/env python3
"""Simulação de conversa com o Fin pelo canal real (Zendesk Messaging / Sunshine Conversations).

O próprio script abre a conversa de teste: não é preciso passar ID nenhum.
A cada simulação ele recria o usuário de simulação (QA_USER) na Sunshine, o que gera
uma conversa NOVA no Fin/Intercom, sem reabrir a anterior.

Comandos (sempre rodar da raiz do projeto):
  abrir "<primeira mensagem do roteiro>" [--sem-preambulo]
        cria a conversa, passa o controle ao Fin, cumpre o preâmbulo de identificação
        e envia a primeira mensagem do roteiro
  send  "<texto>" [--botao] [--anexo URL ...] [--espera 180] [--ocioso 10]
        envia um turno do cliente; com --botao, clica no botão cujo texto é <texto>
  wait  [--espera 180] [--ocioso 10]
        só espera novas respostas do Fin
  encerrar [--sem-transbordo]
        pede um atendente (escalação comum, não cobrada), confere o estado no Fin,
        libera o controle e apaga o usuário de simulação
  status
        mostra a simulação atual

Uma simulação por vez: o estado fica em cache/simulacao-atual.json.
Configuração no .env da raiz (veja .env.example).
Saída: JSON no stdout.
"""
import argparse, base64, datetime, json, os, sys, time, urllib.error, urllib.parse, urllib.request

ESTADO = os.path.join("cache", "simulacao-atual.json")

# Preâmbulo de identificação do workflow (passos fixos antes do atendimento).
# (trecho no texto do Fin OU texto de botão, resposta, é_botão)
PREAMBULO = [
    ("Está tudo correto", "1", False),
    ("Já sou cliente", "Já sou cliente", True),
    ("lembra seu ID de suporte", "Sim", True),
]
FIM_PREAMBULO = "Como posso ajudar"
ABERTURA = "Oi"


# ----------------------------------------------------------------------------- configuração
def carregar_env():
    caminho = os.path.join(os.getcwd(), ".env")
    if os.path.exists(caminho):
        for linha in open(caminho, encoding="utf-8"):
            linha = linha.strip()
            if linha and not linha.startswith("#") and "=" in linha:
                k, v = linha.split("=", 1)
                v = v.split(" #", 1)[0].split("\t#", 1)[0].strip().strip('"').strip("'")
                os.environ.setdefault(k.strip(), v)
    obrig = ["INTERCOM_TOKEN", "SUNCO_APP_ID", "SUNCO_KEY_ID", "SUNCO_SECRET",
             "TEST_USER_EXTERNAL_ID", "EMAIL_SUPORTE_TESTE"]
    faltando = [k for k in obrig if not os.environ.get(k)]
    if faltando:
        sys.exit("ERRO: faltam no .env: " + ", ".join(faltando) + ". Veja .env.example.")


def cfg(nome, padrao=None):
    return os.environ.get(nome, padrao)


def brt(dt):
    return (dt - datetime.timedelta(hours=3)).strftime("%d/%m %H:%M:%S")


def agora():
    return datetime.datetime.now(datetime.timezone.utc)


# ----------------------------------------------------------------------------- HTTP
def http(metodo, url, corpo=None, headers=None, ok404=False):
    dados = json.dumps(corpo).encode() if corpo is not None else None
    r = urllib.request.Request(url, data=dados, method=metodo, headers=headers or {})
    try:
        with urllib.request.urlopen(r, timeout=60) as resp:
            txt = resp.read()
            return json.loads(txt) if txt else {}
    except urllib.error.HTTPError as e:
        if ok404 and e.code == 404:
            return None
        sys.exit(f"ERRO HTTP {e.code} em {metodo} {url.split('?')[0]}: {e.read().decode()[:600]}")


def sc(metodo, caminho, corpo=None, ok404=False):
    base = f"https://{cfg('ZD_SUBDOMAIN', 'contaazul1')}.zendesk.com/sc/v2/apps/{cfg('SUNCO_APP_ID')}"
    auth = base64.b64encode(f"{cfg('SUNCO_KEY_ID')}:{cfg('SUNCO_SECRET')}".encode()).decode()
    return http(metodo, base + caminho, corpo, ok404=ok404, headers={
        "Authorization": f"Basic {auth}", "Content-Type": "application/json", "Accept": "application/json"})


def ic(metodo, caminho, corpo=None):
    return http(metodo, "https://api.intercom.io" + caminho, corpo, headers={
        "Authorization": f"Bearer {cfg('INTERCOM_TOKEN')}", "Intercom-Version": cfg("INTERCOM_VERSION", "2.14"),
        "Content-Type": "application/json", "Accept": "application/json"})


# ----------------------------------------------------------------------------- estado local
def ler_estado():
    try:
        return json.load(open(ESTADO, encoding="utf-8"))
    except FileNotFoundError:
        return None


def gravar_estado(e):
    os.makedirs("cache", exist_ok=True)
    json.dump(e, open(ESTADO, "w", encoding="utf-8"), indent=2)


def exigir_aberta():
    e = ler_estado()
    if not e or e.get("encerrada"):
        sys.exit("ERRO: não há simulação aberta. Rode: sunco_sim.py abrir \"<primeira mensagem>\"")
    return e


# ----------------------------------------------------------------------------- Sunshine
def qa_user():
    return cfg("QA_USER", "qa-fin-simulacao")


def fin_id():
    return cfg("FIN_SWITCHBOARD_INTEGRATION_ID", "6af1c0015875b7d0eeb1f8e6")


def integracao_ativa(conv_id):
    conv = sc("GET", f"/conversations/{conv_id}")["conversation"]
    return conv.get("activeSwitchboardIntegration") or {}


def apagar_usuario_qa():
    sc("DELETE", f"/users/{urllib.parse.quote(qa_user())}", ok404=True)


def metadata_modelo():
    q = urllib.parse.urlencode({"filter[userExternalId]": cfg("TEST_USER_EXTERNAL_ID")})
    convs = (sc("GET", f"/conversations?{q}") or {}).get("conversations", [])
    meta = next((dict(c["metadata"]) for c in convs if c.get("metadata")), {})
    meta["qa"] = "true"
    meta["zen:ticket:tags"] = cfg("QA_TAG", "qa_fin")   # o gatilho do Zendesk isola tickets com essa tag
    return meta


def ids_atuais(conv_id):
    msgs = (sc("GET", f"/conversations/{conv_id}/messages") or {}).get("messages", [])
    return {m.get("id") for m in msgs}


def mensagens_fin(conv_id, excluir=()):
    """Mensagens do Fin, exceto as de IDs em `excluir` (as que já existiam antes do turno)."""
    msgs = (sc("GET", f"/conversations/{conv_id}/messages") or {}).get("messages", [])
    saida = []
    for m in msgs:
        if (m.get("author") or {}).get("type") != "business" or m.get("id") in excluir:
            continue
        recebida = datetime.datetime.fromisoformat(m["received"].replace("Z", "+00:00"))
        c = m.get("content") or {}
        saida.append({
            "id": m.get("id"),
            "hora_brt": brt(recebida),
            "autor": "FIN",
            "texto": c.get("text", ""),
            "botoes": [a.get("text") for a in c.get("actions", []) if a.get("type") == "reply"],
            "_acoes": c.get("actions", []),
        })
    return saida


def payload_botao(conv_id, texto):
    for m in reversed(mensagens_fin(conv_id)):
        for a in m["_acoes"]:
            if a.get("type") == "reply" and a.get("text") == texto:
                return a.get("payload")
    return None


def postar(conv_id, texto, payload=None, anexos=()):
    for url in anexos:
        sc("POST", f"/conversations/{conv_id}/messages", {
            "author": {"type": "user", "userExternalId": qa_user()},
            "content": {"type": "image", "mediaUrl": url}})
    conteudo = {"type": "text", "text": texto}
    if payload:
        conteudo["payload"] = payload
    sc("POST", f"/conversations/{conv_id}/messages", {
        "author": {"type": "user", "userExternalId": qa_user()}, "content": conteudo})


def esperar(conv_id, excluir, espera, ocioso):
    """Espera o Fin responder. Para quando: o Fin ficou `ocioso` s sem mandar nada depois de
    responder (fin_ocioso); o controle saiu do Fin (transbordo); ou estourou `espera` s."""
    inicio, ultima, vistas = time.time(), None, []
    while True:
        time.sleep(3)
        novas = mensagens_fin(conv_id, excluir)
        if len(novas) > len(vistas):
            vistas, ultima = novas, time.time()
        if integracao_ativa(conv_id).get("id") != fin_id():
            parada = "transbordo"
            break
        if ultima and time.time() - ultima >= ocioso:
            parada = "fin_ocioso"
            break
        if time.time() - inicio >= espera:
            parada = "timeout" if vistas else "timeout_sem_resposta"
            break
    for v in vistas:
        v.pop("_acoes", None)
    return {"parada": parada, "partes_novas": vistas}


# ----------------------------------------------------------------------------- Intercom
def contato_intercom():
    ext = f"zendesk-env-{cfg('ZD_SUBDOMAIN', 'contaazul1')}:{qa_user()}"
    r = ic("POST", "/contacts/search", {"query": {"field": "external_id", "operator": "=", "value": ext}})
    dados = r.get("data", [])
    return (dados[0] if dados else None), ext


def preparar_contato_intercom():
    """Grava o e-mail de suporte de teste no contato de simulação: o workflow confirma o e-mail
    salvo em vez de capturar a mensagem de abertura, e nada sobra da simulação anterior."""
    contato, ext = contato_intercom()
    attrs = {"email_suporte_id": cfg("EMAIL_SUPORTE_TESTE")}
    if contato:
        ic("PUT", f"/contacts/{contato['id']}", {"custom_attributes": attrs})
    else:
        ic("POST", "/contacts", {"role": "user", "external_id": ext, "name": "QA Fin Simulação",
                                 "custom_attributes": attrs})


def conversa_intercom(sunco_id, desde_ts, tentativas=12):
    """Acha a conversa espelhada no Intercom pelo external_references (ID da Sunshine)."""
    for _ in range(tentativas):
        contato, _ext = contato_intercom()
        if contato:
            r = ic("POST", "/conversations/search", {
                "query": {"operator": "AND", "value": [
                    {"field": "contact_ids", "operator": "=", "value": contato["id"]},
                    {"field": "created_at", "operator": ">", "value": int(desde_ts) - 60}]},
                "pagination": {"per_page": 20}})
            for c in r.get("conversations", []):
                if any(x.get("id") == sunco_id for x in (c.get("external_references") or [])):
                    return c["id"]
        time.sleep(5)
    return None


def estado_fin(intercom_id):
    if not intercom_id:
        return None
    c = ic("GET", f"/conversations/{intercom_id}")
    return (c.get("custom_attributes") or {}).get("Fin AI Agent resolution state")


# ----------------------------------------------------------------------------- comandos
def cmd_abrir(a):
    e = ler_estado()
    if e and not e.get("encerrada"):
        sys.exit(f"ERRO: a simulação {e['conversa_sunshine']} ainda está aberta. "
                 "Rode 'sunco_sim.py encerrar' antes de abrir outra.")
    t0, t0_ts = agora(), time.time()
    meta = metadata_modelo()

    apagar_usuario_qa()
    sc("POST", "/users", {"externalId": qa_user(), "profile": {"givenName": "QA", "surname": "Fin Simulação"}})
    conv_id = sc("POST", "/conversations", {
        "type": "personal", "participants": [{"userExternalId": qa_user()}], "metadata": meta})["conversation"]["id"]
    estado = {"conversa_sunshine": conv_id, "conversa_intercom": None, "aberta_em": t0.isoformat(),
              "encerrada": False, "transbordada": False}
    gravar_estado(estado)

    preparar_contato_intercom()
    sc("POST", f"/conversations/{conv_id}/passControl", {"switchboardIntegration": fin_id()})
    if integracao_ativa(conv_id).get("id") != fin_id():
        sc("POST", f"/conversations/{conv_id}/releaseControl", {})
        apagar_usuario_qa()
        estado["encerrada"] = True
        gravar_estado(estado)
        sys.exit("ERRO: o controle não ficou com o Fin. Usuário de simulação apagado; nada foi enviado.")

    preambulo = {"executado": not a.sem_preambulo, "passos": 0, "concluido": a.sem_preambulo}
    if not a.sem_preambulo:
        antes = ids_atuais(conv_id)
        postar(conv_id, ABERTURA)
        for _ in range(8):
            r = esperar(conv_id, antes, 120, 10)
            if r["parada"] != "fin_ocioso":
                break
            textos = " ".join(p["texto"] for p in r["partes_novas"])
            botoes = [b for p in r["partes_novas"] for b in p["botoes"]]
            if FIM_PREAMBULO in textos:
                preambulo["concluido"] = True
                break
            regra = next(((resp, btn) for gat, resp, btn in PREAMBULO
                          if gat in textos or gat in botoes), None)
            if not regra:
                break
            resp, btn = regra
            pl = payload_botao(conv_id, resp) if btn else None
            antes = ids_atuais(conv_id)
            postar(conv_id, resp, pl)
            preambulo["passos"] += 1
        if not preambulo["concluido"]:
            estado["conversa_intercom"] = conversa_intercom(conv_id, t0_ts)
            gravar_estado(estado)
            print(json.dumps({"erro": "preambulo_incompleto",
                              "mensagem": "O workflow não chegou ao 'Como posso ajudar'. Veja a conversa no "
                                          "Intercom e rode 'encerrar'. Não registre os textos do preâmbulo "
                                          "(têm e-mail e ID de suporte).",
                              **estado, "preambulo": preambulo}, ensure_ascii=False, indent=2))
            return

    antes = ids_atuais(conv_id)
    postar(conv_id, a.texto)
    r = esperar(conv_id, antes, a.espera, a.ocioso)
    estado["conversa_intercom"] = conversa_intercom(conv_id, t0_ts)
    estado["transbordada"] = r["parada"] == "transbordo"
    gravar_estado(estado)
    print(json.dumps({**estado, "preambulo": preambulo, "cliente": a.texto, **r}, ensure_ascii=False, indent=2))


def cmd_send(a):
    e = exigir_aberta()
    conv_id = e["conversa_sunshine"]
    if integracao_ativa(conv_id).get("id") != fin_id():
        sys.exit("ERRO: o Fin não está mais no controle (houve transbordo). Rode 'encerrar'.")
    payload = None
    if a.botao:
        payload = payload_botao(conv_id, a.texto)
        if not payload:
            sys.exit(f"ERRO: botão '{a.texto}' não encontrado nas mensagens do Fin.")
    antes = ids_atuais(conv_id)
    postar(conv_id, a.texto, payload, a.anexo)
    r = esperar(conv_id, antes, a.espera, a.ocioso)
    if r["parada"] == "transbordo":
        e["transbordada"] = True
        gravar_estado(e)
    print(json.dumps({"cliente": a.texto, "clique_botao": bool(payload), **r}, ensure_ascii=False, indent=2))


def cmd_wait(a):
    e = exigir_aberta()
    conv_id = e["conversa_sunshine"]
    print(json.dumps(esperar(conv_id, ids_atuais(conv_id), a.espera, a.ocioso), ensure_ascii=False, indent=2))


def cmd_encerrar(a):
    e = ler_estado()
    if not e or e.get("encerrada"):
        apagar_usuario_qa()
        print(json.dumps({"mensagem": "Nenhuma simulação aberta. Usuário de simulação conferido/apagado."},
                         ensure_ascii=False))
        return
    conv_id = e["conversa_sunshine"]
    passos_transbordo = []
    if not a.sem_transbordo and not e.get("transbordada"):
        if integracao_ativa(conv_id).get("id") == fin_id():
            # Em algumas conversas o Fin oferece "Seguir para a fila" ou "Abrir chamado".
            # Sempre "Seguir para a fila": é o que gera o transbordo que o gatilho do Zendesk encerra.
            botao_fila = cfg("QA_BOTAO_FILA", "Seguir para a fila")
            ultimas = mensagens_fin(conv_id)[-3:]
            if any(botao_fila in m["botoes"] for m in ultimas):
                r = {"parada": "fin_ocioso", "partes_novas": ultimas}   # botões já na tela: só clicar
            else:
                antes = ids_atuais(conv_id)
                texto = cfg("QA_TEXTO_TRANSBORDO", "Quero falar com um atendente")
                postar(conv_id, texto)
                passos_transbordo.append(texto)
                r = esperar(conv_id, antes, 120, 10)
            for _ in range(2):
                if r["parada"] == "transbordo":
                    break
                if not any(botao_fila in p.get("botoes", []) for p in r["partes_novas"]):
                    break
                pl = payload_botao(conv_id, botao_fila)
                antes = ids_atuais(conv_id)
                postar(conv_id, botao_fila, pl)
                passos_transbordo.append(botao_fila + " (clique no botão)")
                r = esperar(conv_id, antes, 120, 10)
    e["conversa_intercom"] = e.get("conversa_intercom") or conversa_intercom(
        conv_id, datetime.datetime.fromisoformat(e["aberta_em"]).timestamp())
    est = None
    for _ in range(6):
        est = estado_fin(e["conversa_intercom"])
        if est and est != "Assumed Resolution":
            break
        time.sleep(5)
    sc("POST", f"/conversations/{conv_id}/releaseControl", {}, ok404=True)
    apagar_usuario_qa()
    e["encerrada"] = True
    e["estado_fin"] = est
    gravar_estado(e)
    if est == "Escalated":
        alerta = None
    elif est is None:
        alerta = "Estado do Fin não encontrado; confira a conversa no Intercom."
    else:
        alerta = f"ATENÇÃO: terminou como '{est}', não como escalação comum; esta conversa pode ser cobrada."
    print(json.dumps({
        "conversa_intercom": e["conversa_intercom"], "conversa_sunshine": conv_id,
        "estado_fin": est,
        "passos_transbordo": passos_transbordo,
        "alerta": alerta,
        "proximo_passo": f"intercom_sim.py dump {e['conversa_intercom']} <pasta>/raw/<arquivo>.json"
    }, ensure_ascii=False, indent=2))


def cmd_status(_a):
    print(json.dumps(ler_estado() or {"mensagem": "nenhuma simulação registrada"}, ensure_ascii=False, indent=2))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("abrir"); s.add_argument("texto"); s.add_argument("--sem-preambulo", action="store_true")
    s.add_argument("--espera", type=int, default=180); s.add_argument("--ocioso", type=int, default=10)
    s = sub.add_parser("send"); s.add_argument("texto"); s.add_argument("--botao", action="store_true")
    s.add_argument("--anexo", action="append", default=[])
    s.add_argument("--espera", type=int, default=180); s.add_argument("--ocioso", type=int, default=10)
    s = sub.add_parser("wait")
    s.add_argument("--espera", type=int, default=180); s.add_argument("--ocioso", type=int, default=10)
    s = sub.add_parser("encerrar"); s.add_argument("--sem-transbordo", action="store_true")
    sub.add_parser("status")
    a = ap.parse_args()
    carregar_env()
    {"abrir": cmd_abrir, "send": cmd_send, "wait": cmd_wait, "encerrar": cmd_encerrar,
     "status": cmd_status}[a.cmd](a)


if __name__ == "__main__":
    main()
