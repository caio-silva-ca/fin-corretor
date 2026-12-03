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
    out, i, linhas = [], 0, texto.splitlines()
    para = []

    def fecha_para():
        if para:
            out.append("<p>" + "<br>".join(inline(x) for x in para) + "</p>")
            para.clear()

    while i < len(linhas):
        l = linhas[i].rstrip()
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


def secoes(texto, nivel=2):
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
        miolo = secoes(corpo, nivel + 1) if nivel < 3 else md(corpo)
        if titulo is None:
            if corpo.strip():
                out.append(miolo)
        else:
            out.append(f'<details class="sub n{nivel}"><summary>{inline(titulo)}</summary><div class="subcorpo">{miolo}</div></details>')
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
    livre = re.search(r"^STATUS:\s*(.+?)\s*$", t, re.M)
    if livre and re.match(r"Corrigido anteriormente", livre.group(1), re.I):
        return "bom", livre.group(1)
    if livre and not re.match(r"N[ÃA]O EXECUTADA", livre.group(1), re.I):
        return "pendente", livre.group(1)
    m = re.search(r"^Veredito:\s*(Resolvido|Parcial|Não resolvido|Inconclusivo)\s*$", t, re.M)
    if not m:
        return "pendente", "Sem veredito"
    return {"Resolvido": ("bom", "Resolvido"), "Parcial": ("duvida", "Parcial"),
            "Não resolvido": ("ruim", "Não resolvido"), "Inconclusivo": ("duvida", "Inconclusivo")}[m.group(1)]


VAZIO = {
    "antes": "A primeira simulação ainda não rodou. Rode <code>/fin-analisar</code> com uma conversa de teste aberta.",
    "correcao": "Ainda não há proposta de correção. Ela é gerada logo depois da primeira simulação.",
    "depois": "A simulação depois ainda não rodou. Quando implementar a correção, rode <code>/fin-revalidar</code> com uma nova conversa de teste aberta.",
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
                "correcao": secoes(sem_h1(corr)) if corr else "",
                "depois": secoes(sem_h1(depois)) if depois else "",
            },
        })
    return itens


# ---------- HTML ----------
PAGINA = r"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>Correções do Fin</title>
<style>
:root{
  --fundo:#EEF1F5; --papel:#FFFFFF; --tinta:#17202E; --suave:#5B6778; --linha:#D5DBE4;
  --azul:#1F4FD1; --bom:#2E7D4F; --ruim:#C0392B; --duvida:#B5761A; --pendente:#8A94A3;
  --bom-bg:#E3F2E9; --ruim-bg:#FBE6E3; --duvida-bg:#FBF0DC; --pendente-bg:#ECEFF3;
  color-scheme:light;
}
*{box-sizing:border-box}
html,body{margin:0;background:var(--fundo);color:var(--tinta)}
body{font:15px/1.55 "Segoe UI",system-ui,-apple-system,Roboto,"Helvetica Neue",Arial,sans-serif;
  padding:env(safe-area-inset-top,0) 0 env(safe-area-inset-bottom,0)}
a{color:var(--azul)}
:focus-visible{outline:2px solid var(--azul);outline-offset:2px}
.casca{max-width:1080px;margin:0 auto;padding:28px 20px 60px}
header h1{font-size:26px;line-height:1.2;margin:0 0 4px;font-weight:650;letter-spacing:-.01em}
header p{margin:0;color:var(--suave)}
.resumo{display:flex;gap:28px;flex-wrap:wrap;margin:22px 0 18px}
.resumo div{font-size:13px;color:var(--suave)}
.resumo b{display:block;font-size:24px;color:var(--tinta);font-weight:650}
.busca{width:100%;max-width:360px;padding:9px 12px;border:1px solid var(--linha);border-radius:8px;
  background:var(--papel);color:var(--tinta);font:inherit;margin-bottom:14px}
.lista{background:var(--papel);border:1px solid var(--linha);border-radius:10px;overflow:hidden}
.linha{display:grid;grid-template-columns:170px 1fr 360px;gap:16px;align-items:center;
  padding:14px 18px;border-top:1px solid var(--linha);text-decoration:none;color:inherit}
.linha:first-child{border-top:0}
.linha:hover{background:var(--fundo)}
.conv{font-variant-numeric:tabular-nums;font-weight:600}
.conv small{display:block;font-weight:400;color:var(--suave)}
.tit{min-width:0}
.tit span{display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.tit small{color:var(--suave)}
.trilha{display:grid;grid-template-columns:repeat(4,1fr);gap:4px}
.etapa{font-size:12px;line-height:1.3;padding:6px 8px;border-radius:4px;border-left:3px solid}
.etapa em{font-style:normal;display:block;color:var(--suave);font-size:11px}
.bom{background:var(--bom-bg);border-color:var(--bom)}
.ruim{background:var(--ruim-bg);border-color:var(--ruim)}
.duvida{background:var(--duvida-bg);border-color:var(--duvida)}
.pendente{background:var(--pendente-bg);border-color:var(--pendente)}
.vazio{padding:40px 18px;text-align:center;color:var(--suave)}
.voltar{display:inline-block;margin-bottom:16px;text-decoration:none;font-weight:500}
.cab h1{font-size:24px;margin:0 0 6px}
.cab p{margin:0;color:var(--suave)}
.cab .trilha{max-width:560px;margin:16px 0 12px}
details.bloco{background:var(--papel);border:1px solid var(--linha);border-radius:10px;margin:0 0 12px;overflow:hidden}
summary{cursor:pointer;list-style:none}
summary::-webkit-details-marker{display:none}
summary::before{content:"";display:inline-block;width:7px;height:7px;margin-right:12px;flex:none;
  border-right:2px solid var(--suave);border-bottom:2px solid var(--suave);transform:rotate(-45deg);transition:transform .15s}
details[open]>summary::before{transform:rotate(45deg)}
details.bloco>summary{font-size:17px;font-weight:600;padding:14px 20px;display:flex;align-items:center;gap:0}
details.bloco>summary .etapa{margin-left:auto;font-weight:500}
details.bloco[open]>summary{border-bottom:1px solid var(--linha)}
details.sub{border-top:1px solid var(--linha)}
details.sub:first-child{border-top:0}
details.sub>summary{display:flex;align-items:center;padding:10px 0;font-weight:600}
details.sub.n3>summary{font-weight:500;padding:8px 0 8px 18px}
details.sub.n3>.subcorpo{padding-left:18px}
.subcorpo{padding:0 0 10px 19px}
.acoes{display:flex;gap:8px;margin:0 0 12px}
.acoes button{font:inherit;font-size:13px;padding:6px 12px;border:1px solid var(--linha);border-radius:6px;
  background:var(--papel);color:var(--tinta);cursor:pointer}
.ficha{display:flex;flex-wrap:wrap;gap:6px 22px;margin:0 0 14px;font-size:14px}
.ficha span{color:var(--suave)}
.corpo{padding:4px 20px 8px;max-width:100%}
.corpo h2{font-size:16px;margin:20px 0 6px}
.corpo h3,.corpo h4,.corpo h5{font-size:15px;margin:16px 0 4px}
.corpo p{margin:8px 0;max-width:80ch}
.corpo ul,.corpo ol{padding-left:22px;max-width:80ch}
.corpo li.check{list-style:none;margin-left:-20px}
.corpo code{background:var(--fundo);padding:1px 5px;border-radius:4px;font-size:13px}
.corpo pre{background:var(--fundo);padding:12px;border-radius:6px;overflow-x:auto;font-size:13px;white-space:pre-wrap}
.tabela{overflow-x:auto;margin:10px 0}
table{border-collapse:collapse;width:100%;font-size:14px}
th,td{text-align:left;vertical-align:top;padding:7px 10px;border-bottom:1px solid var(--linha)}
th{color:var(--suave);font-weight:600}
.sem{color:var(--suave);padding:16px 20px;margin:0}
@media (max-width:820px){
  .linha{grid-template-columns:1fr}
  .tit span{white-space:normal}
}
@media (prefers-reduced-motion:reduce){summary::before{transition:none}}
</style>
</head>
<body>
<div class="casca">
  <main id="painel">
    <header>
      <h1>Correções do Fin</h1>
      <p>Conversas analisadas pelo Fin Corretor. Atualizado em __GERADO__.</p>
    </header>
    <div class="resumo" id="resumo"></div>
    <input class="busca" id="busca" type="search" placeholder="Buscar por ID da conversa ou título do card" aria-label="Buscar conversa">
    <div class="lista" id="lista"></div>
  </main>
  <main id="detalhe" hidden></main>
</div>
<script id="dados" type="application/json">__DADOS__</script>
<script>
const itens = JSON.parse(document.getElementById('dados').textContent);
const esc = s => String(s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const trilha = et => '<div class="trilha">' + et.map(e =>
  `<div class="etapa ${e.classe}"><em>${esc(e.nome)}</em>${esc(e.rotulo)}</div>`).join('') + '</div>';
const VAZIO = __VAZIO__;

function resumo(){
  const conta = f => itens.filter(f).length;
  document.getElementById('resumo').innerHTML = [
    ['Conversas', itens.length],
    ['Erro continua na 1ª simulação', conta(i => i.etapas[1].classe === 'ruim')],
    ['Aguardando correção', conta(i => i.etapas[3].rotulo === 'Aguardando correção')],
    ['Resolvidas', conta(i => i.etapas[3].rotulo === 'Resolvido')],
  ].map(([r, n]) => `<div><b>${n}</b>${esc(r)}</div>`).join('');
}

function lista(filtro=''){
  const f = filtro.trim().toLowerCase();
  const vis = itens.filter(i => !f || i.id.includes(f) || i.titulo.toLowerCase().includes(f));
  document.getElementById('lista').innerHTML = vis.length ? vis.map(i => `
    <a class="linha" href="#c-${esc(i.id)}">
      <div class="conv">${esc(i.id)}<small>${esc(i.data)}</small></div>
      <div class="tit"><span>${esc(i.titulo)}</span><small>${esc(i.alavancas || 'Alavanca não definida')}</small></div>
      ${trilha(i.etapas)}
    </a>`).join('')
    : `<div class="vazio">${itens.length ? 'Nenhuma conversa encontrada para essa busca.' : 'Nenhuma conversa analisada ainda. Rode /fin-analisar com o link de um card.'}</div>`;
}

function bloco(titulo, html, etapa, chave){
  const sel = etapa ? `<span class="etapa ${etapa.classe}">${esc(etapa.rotulo)}</span>` : '';
  return `<details class="bloco"><summary>${titulo}${sel}</summary>${html ? `<div class="corpo">${html}</div>` : `<p class="sem">${VAZIO[chave]}</p>`}</details>`;
}
function todos(abrir){ document.querySelectorAll('#detalhe details').forEach(d => d.open = abrir); }

function detalhe(id){
  const i = itens.find(x => x.id === id);
  const d = document.getElementById('detalhe');
  if (!i) { location.hash = ''; return; }
  d.innerHTML = `
    <a class="voltar" href="#">← Todas as conversas</a>
    <div class="cab">
      <h1>${esc(i.titulo)}</h1>
      <p>Conversa ${esc(i.id)} · analisada em ${esc(i.data)}${i.card ? ` · <a href="${esc(i.card)}" target="_blank" rel="noopener">abrir card</a>` : ''}</p>
      ${trilha(i.etapas)}
      <div class="ficha"><div><span>Alavancas:</span> ${esc(i.alavancas || 'não definida')}</div><div><span>Confiança:</span> ${esc(i.confianca || '-')}</div></div>
    </div>
    <div class="acoes"><button type="button" onclick="todos(true)">Abrir tudo</button><button type="button" onclick="todos(false)">Fechar tudo</button></div>
    ${bloco('Análise', i.secoes.analise, {classe:'bom', rotulo:'Feita'}, 'analise')}
    ${bloco('Simulação antes da correção', i.secoes.antes, i.etapas[1], 'antes')}
    ${bloco('Correção sugerida', i.secoes.correcao, i.etapas[2], 'correcao')}
    ${bloco('Simulação depois da correção', i.secoes.depois, i.etapas[3], 'depois')}`;
}

function rota(){
  const h = location.hash.slice(1);
  const emDetalhe = h.startsWith('c-');
  document.getElementById('painel').hidden = emDetalhe;
  document.getElementById('detalhe').hidden = !emDetalhe;
  if (emDetalhe) { detalhe(h.slice(2)); window.scrollTo(0, 0); }
}
document.getElementById('busca').addEventListener('input', e => lista(e.target.value));
window.addEventListener('hashchange', rota);
resumo(); lista(); rota();
</script>
</body>
</html>
"""


def main():
    itens = coletar()
    dados = json.dumps(itens, ensure_ascii=False).replace("</", "<\\/")
    agora = datetime.datetime.now().strftime("%d/%m/%Y %H:%M")
    pagina = (PAGINA.replace("__DADOS__", dados)
                    .replace("__VAZIO__", json.dumps(VAZIO, ensure_ascii=False))
                    .replace("__GERADO__", agora))
    os.makedirs(LOGS, exist_ok=True)
    open(SAIDA, "w", encoding="utf-8").write(pagina)
    print(f"{SAIDA} gerado com {len(itens)} conversa(s).")


if __name__ == "__main__":
    main()
