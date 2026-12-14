#!/usr/bin/env python3
"""Gera logs/dashboard.html a partir das pastas de log de cada card.

Uso (da raiz do projeto):  python3 .claude/skills/fin-corretor/scripts/gerar_dashboard.py

Lê logs/<data>_<slug>_<id-conversa>/{00-analise,01-simulacao-antes,02-correcao,03-simulacao-depois}.md
e gera um único HTML, sem dependências externas:
- página inicial com todas as conversas analisadas e a situação de cada etapa;
- uma página por conversa (logs/dashboard.html#c-<id>) com análise (sem a Localização do erro),
  simulação antes, correção sugerida e simulação depois.
"""
import html, json, os, re, sys, datetime

LOGS = os.path.join(os.getcwd(), "logs")
SAIDA = os.path.join(LOGS, "dashboard.html")


# ---------- Markdown → HTML (subconjunto usado nos logs) ----------
def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2" target="_blank" rel="noopener">\1</a>', t)
    t = re.sub(r'(?<!href=")(?<!">)(https?://[^\s<|]+)', r'<a href="\1" target="_blank" rel="noopener">\1</a>', t)
    return t


def md(texto):
    out, i = [], 0
    # tira o ">" de citação antes de tudo: listas dentro de citação travavam o laço de itens
    linhas = [re.sub(r"^>\s?", "", x) for x in texto.splitlines()]
    para = []

    def fecha_para():
        if para:
            out.append("<p>" + "<br>".join(inline(x) for x in para) + "</p>")
            para.clear()

    while i < len(linhas):
        l = re.sub(r"^>\s?", "", linhas[i].rstrip())  # citação "> texto" vira texto normal
        if l.startswith("```"):
            fecha_para(); bloco = []; i += 1
            while i < len(linhas) and not linhas[i].startswith("```"):
                bloco.append(linhas[i]); i += 1
            out.append("<pre>" + html.escape("\n".join(bloco)) + "</pre>"); i += 1; continue
        m = re.match(r"^(#{1,4})\s+(.*)", l)
        if m:
            fecha_para(); n = min(len(m.group(1)) + 1, 5)
            out.append(f"<h{n}>{inline(m.group(2))}</h{n}>"); i += 1; continue
        if l.startswith("|"):
            fecha_para(); rows = []
            while i < len(linhas) and linhas[i].startswith("|"):
                cel = [c.strip() for c in linhas[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{2,}:?", c) for c in cel if c):
                    rows.append(cel)
                i += 1
            if rows:
                h = "".join(f"<th>{inline(c)}</th>" for c in rows[0])
                b = "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in rows[1:])
                out.append(f'<div class="tabela"><table><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table></div>')
            continue
        if re.match(r"^\s*(-|\d+\.)\s+", l):
            fecha_para(); ordenada = bool(re.match(r"^\s*\d+\.", l)); itens = []
            while i < len(linhas) and re.match(r"^\s*(-|\d+\.)\s+", linhas[i]):
                it = re.sub(r"^\s*(-|\d+\.)\s+", "", linhas[i].rstrip())
                cb = re.match(r"^\[( |x|X)\]\s*(.*)", it)
                if cb:
                    marca = "☑" if cb.group(1).lower() == "x" else "☐"
                    itens.append(f'<li class="check"><span aria-hidden="true">{marca}</span> {inline(cb.group(2))}</li>')
                else:
                    itens.append(f"<li>{inline(it)}</li>")
                i += 1
                while i < len(linhas) and linhas[i].startswith("   ") and linhas[i].strip() and not re.match(r"^\s*(-|\d+\.)\s+", linhas[i]):
                    itens[-1] = itens[-1][:-5] + "<br>" + inline(linhas[i].strip()) + "</li>"; i += 1
            tag = "ol" if ordenada else "ul"
            out.append(f"<{tag}>{''.join(itens)}</{tag}>"); continue
        if not l.strip() or l.strip() == "---":
            fecha_para(); i += 1; continue
        para.append(l); i += 1
    fecha_para()
    return "\n".join(out)


def secoes(texto, nivel=2, abrir=False):
    """Quebra o markdown nos títulos do nível dado; cada seção vira um bloco recolhível."""
    marca = "#" * nivel + " "
    partes, atual, titulo = [], [], None
    for l in texto.splitlines():
        if l.startswith(marca):
            partes.append((titulo, "\n".join(atual))); atual, titulo = [], l[len(marca):].strip()
        else:
            atual.append(l)
    partes.append((titulo, "\n".join(atual)))
    out = []
    for titulo, corpo in partes:
        miolo = secoes(corpo, nivel + 1, abrir) if nivel < 3 else md(corpo)
        if titulo is None:
            if corpo.strip():
                out.append(miolo)
        else:
            out.append(f'<details class="sub n{nivel}"{" open" if abrir else ""}><summary>{inline(titulo)}</summary><div class="subcorpo">{miolo}</div></details>')
    return "\n".join(out)


# ---------- Leitura das pastas ----------
def ler(pasta, nome):
    p = os.path.join(pasta, nome)
    return open(p, encoding="utf-8").read() if os.path.exists(p) else None


def sem_h1(t):
    return re.sub(r"^# .*\n?", "", t, count=1, flags=re.M)


def sem_localizacao(t):
    """Remove o parágrafo 'Localização:' e a lista logo abaixo dele."""
    linhas, out, pulando = t.splitlines(), [], False
    for l in linhas:
        if re.match(r"^\s*Localiza[çc][ãa]o( do erro)?\s*:", l, re.I):
            pulando = True; continue
        if pulando:
            # pula linhas em branco, itens de lista e continuações até o próximo parágrafo
            if not l.strip() or re.match(r"^\s*(-|\d+\.)\s+", l) or l.startswith("  "):
                continue
            pulando = False
        out.append(l)
    return "\n".join(out)


def sem_cabecalho(t):
    """Tira as linhas Card/Conversa original/Analisado em, que já aparecem no topo da página."""
    return re.sub(r"^(Card|Conversa original|Analisado em)\s*:.*\n?", "", t, flags=re.M)


def campo(t, rotulo):
    m = re.search(rf"^{rotulo}\s*:\s*(.+)$", t or "", re.M)
    return m.group(1).strip() if m else ""


def status_antes(t):
    if not t:
        return "pendente", "Não rodou"
    if re.search(r"STATUS:\s*N[ÃA]O EXECUTADA", t, re.I):
        return "pendente", "Não rodou"
    m = re.search(r"^Problema continua:\s*(Sim|Não|Inconclusivo)\s*$", t, re.M)
    if not m:
        return "pendente", "Sem veredito"
    return {"Sim": ("ruim", "Erro continua"), "Não": ("bom", "Erro não ocorre"),
            "Inconclusivo": ("duvida", "Inconclusivo")}[m.group(1)]


def status_depois(t):
    if not t:
        return "pendente", "Aguardando correção"
    m = re.search(r"^Veredito:\s*(Resolvido|Parcial|Não resolvido|Inconclusivo)\s*$", t, re.M)
    if not m:
        return "pendente", "Sem veredito"
    return {"Resolvido": ("bom", "Resolvido"), "Parcial": ("duvida", "Parcial"),
            "Não resolvido": ("ruim", "Não resolvido"), "Inconclusivo": ("duvida", "Inconclusivo")}[m.group(1)]


VAZIO = {
    "antes": "A primeira simulação ainda não rodou. Rode <code>/fin-analisar</code> com o link do card.",
    "correcao": "Ainda não há proposta de correção. Ela é gerada logo depois da primeira simulação.",
    "depois": "A simulação depois ainda não rodou. Quando implementar a correção, rode <code>/fin-revalidar</code> com o link do card.",
}


def coletar():
    itens = []
    if not os.path.isdir(LOGS):
        return itens
    for nome in sorted(os.listdir(LOGS), reverse=True):
        pasta = os.path.join(LOGS, nome)
        a = ler(pasta, "00-analise.md") if os.path.isdir(pasta) else None
        if not a:
            continue
        m = re.match(r"^(\d{4}-\d{2}-\d{2})_.*_(\d+)$", nome)
        data, conv = (m.group(1), m.group(2)) if m else ("", nome)
        antes, corr, depois = ler(pasta, "01-simulacao-antes.md"), ler(pasta, "02-correcao.md"), ler(pasta, "03-simulacao-depois.md")
        titulo = (re.search(r"^# (.+)$", a, re.M) or [None, conv])[1]
        titulo = re.sub(rf"^{conv}\s*[—-]\s*", "", titulo) or titulo
        sa, sd = status_antes(antes), status_depois(depois)
        itens.append({
            "id": conv, "pasta": nome, "titulo": titulo,
            "data": datetime.date.fromisoformat(data).strftime("%d/%m/%Y") if data else "",
            "card": campo(a, "Card"), "alavancas": campo(a, "Alavancas"),
            "confianca": campo(a, "Confiança").split(" ")[0],
            "etapas": [
                {"nome": "Análise", "classe": "bom", "rotulo": "Feita"},
                {"nome": "Antes", "classe": sa[0], "rotulo": sa[1]},
                {"nome": "Correção", "classe": "bom" if corr else "pendente", "rotulo": "Proposta" if corr else "Pendente"},
                {"nome": "Depois", "classe": sd[0], "rotulo": sd[1]},
            ],
            "secoes": {
                "analise": secoes(sem_cabecalho(sem_localizacao(sem_h1(a)))),
                "antes": secoes(sem_h1(antes)) if antes else "",
                "correcao": secoes(sem_h1(corr), abrir=True) if corr else "",
                "depois": secoes(sem_h1(depois)) if depois else "",
            },
        })
    return itens


# ---------- HTML ----------
# O design fica em dashboard_template.html (mesma pasta). Edite o design lá: logs/dashboard.html é
# regenerado por inteiro a cada etapa. O template tem o marcador __DADOS__ (JSON das conversas).
TEMPLATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dashboard_template.html")


def main():
    itens = coletar()
    dados = json.dumps(itens, ensure_ascii=False).replace("</", "<\\/")
    pagina = open(TEMPLATE, encoding="utf-8").read()
    if "__DADOS__" not in pagina:
        sys.exit("ERRO: o template " + TEMPLATE + " não tem o marcador __DADOS__.")
    pagina = pagina.replace("__DADOS__", dados)
    os.makedirs(LOGS, exist_ok=True)
    open(SAIDA, "w", encoding="utf-8").write(pagina)
    print(f"{SAIDA} gerado com {len(itens)} conversa(s).")


if __name__ == "__main__":
    main()
