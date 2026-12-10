#!/usr/bin/env python3
"""Hook SessionStart: mostra a dica de comandos na primeira sessão do projeto.

Na primeira vez (sem o arquivo cache/.dica-vista), mostra a dica completa e cria o arquivo.
Nas próximas, não mostra nada, exceto se faltar configuração (.env sem token).
Para ver a dica de novo: /fin-ajuda (ou apague cache/.dica-vista).
"""
import json, os

raiz = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
marca = os.path.join(raiz, "cache", ".dica-vista")
env = os.path.join(raiz, ".env")

OBRIGATORIAS = ["INTERCOM_TOKEN", "SUNCO_APP_ID", "SUNCO_KEY_ID", "SUNCO_SECRET",
                "TEST_USER_EXTERNAL_ID", "EMAIL_SUPORTE_TESTE"]
valores = {}
if os.path.exists(env):
    for l in open(env, encoding="utf-8"):
        if "=" in l and not l.strip().startswith("#"):
            k, v = l.strip().split("=", 1)
            valores[k.strip()] = v.strip()
faltando = [k for k in OBRIGATORIAS if not valores.get(k) or "coloque_aqui" in valores.get(k, "")]

DICA = """Fin Corretor — comandos
  /fin-analisar <link do card>
      análise + simulação antes + correção sugerida + dashboard
  /fin-revalidar <link do card>
      simulação depois + veredito + dashboard
  /fin-ajuda   mostra esta dica de novo
Vários cards: passe todos no mesmo /fin-analisar.
Dashboard local: logs/dashboard.html"""

avisos = []
if faltando:
    avisos.append("Faltam no .env: " + ", ".join(faltando) + ". Veja .env.example.")

primeira = not os.path.exists(marca)
if not primeira and not avisos:
    raise SystemExit(0)

msg = (DICA if primeira else "Fin Corretor") + ("\n\n" + "\n".join(avisos) if avisos else "")
if primeira:
    os.makedirs(os.path.dirname(marca), exist_ok=True)
    open(marca, "w").close()

print(json.dumps({
    "systemMessage": msg,
    "hookSpecificOutput": {
        "hookEventName": "SessionStart",
        "additionalContext": "Se o usuário ainda não pediu nada específico, comece a primeira resposta mostrando esta dica, em português:\n" + msg,
    },
}, ensure_ascii=False))
