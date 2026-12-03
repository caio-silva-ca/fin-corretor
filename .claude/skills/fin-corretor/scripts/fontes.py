#!/usr/bin/env python3
"""Extrai as fontes do Fin de um get_conversation do Intercom salvo em arquivo.

Uso: python3 fontes.py <arquivo_get_conversation.json>

Imprime:
1. Fontes da conversa (ai_agent.content_sources): tipo, id, título.
2. Respostas de IA da Cami com horário de Brasília e as citações inline
   (data-entity-id / link "Source:") encontradas no corpo de cada uma.
"""
import json, re, sys, datetime, html

raw = open(sys.argv[1], encoding="utf-8").read()
try:
    data = json.loads(raw)
    if isinstance(data, list):  # formato do arquivo salvo pela ferramenta
        raw = data[0]["text"]
except Exception:
    pass
conv = json.loads(raw[raw.find("{"):raw.rfind("}") + 1])
if "conversation" in conv and "conversation_parts" not in conv:
    conv = conv["conversation"]

def brt(ts):
    return datetime.datetime.fromtimestamp(ts - 3 * 3600, datetime.timezone.utc).strftime("%d/%m %H:%M")

print("== Fontes da conversa (ai_agent.content_sources) ==")
srcs = ((conv.get("ai_agent") or {}).get("content_sources") or {}).get("content_sources") or []
for s in srcs:
    m = re.search(r"id=(\d+)", s.get("url") or "")
    print(f"{s.get('content_type')}\t{m.group(1) if m else '-'}\t{s.get('title')}")
if not srcs:
    print("(nenhuma)")

print("\n== Respostas de IA e citações inline ==")
for p in conv["conversation_parts"]["conversation_parts"]:
    a = p.get("author") or {}
    # inclui respostas geradas dentro de procedimentos (autor bot sem is_ai_answer)
    if p.get("part_type") != "comment" or not (a.get("is_ai_answer") or a.get("type") == "bot"):
        continue
    body = p.get("body") or ""
    cites = set()
    for m in re.finditer(r'data-entity-id="(\d+)"[^>]*href="([^"]+)"[^>]*title="([^"]*)"', body):
        cites.add(f"{m.group(1)} | {html.unescape(m.group(3))} | {m.group(2)}")
    for m in re.finditer(r'href="(https://[^"]*(?:intercom\.help|ajuda\.contaazul\.com)[^"]*)"', body):
        if not any(m.group(1) in c for c in cites):
            cites.add(f"- | {m.group(1)}")
    texto = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", body))).strip()[:160]
    print(f"[{brt(p['created_at'])}] {texto}")
    for c in sorted(cites):
        print(f"    citação: {c}")
    if not cites:
        print("    citação: (nenhuma)")
