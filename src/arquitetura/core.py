"""Núcleo do ARA 725 Arquitetura Visual.

Lê código-fonte (Python, JS/TS e Go) só com a stdlib, extrai os imports,
monta o grafo de módulos e mede a arquitetura: arestas, ciclos (componentes
fortemente conexos), camadas topológicas, fan-in/fan-out, módulos centrais
e órfãos. Também desenha o diagrama SVG do grafo. Nada sai da máquina.
"""
from __future__ import annotations

import ast
import os
import re
from pathlib import Path

EXTENSOES = {
    ".py": "Python",
    ".js": "JavaScript", ".jsx": "JavaScript", ".mjs": "JavaScript",
    ".ts": "TypeScript", ".tsx": "TypeScript",
    ".go": "Go",
}
IGNORAR_PASTAS = {"node_modules", "__pycache__", ".git", "dist", "build", "vendor"}


def nome_modulo(caminho: str) -> str:
    """'loja/pedidos.py' -> 'loja.pedidos'; 'web/index.ts' -> 'web'."""
    p = caminho.replace("\\", "/").lstrip("./")
    base, _ = os.path.splitext(p)
    partes = [x for x in base.split("/") if x and x != "."]
    if partes and partes[-1] in ("__init__", "index"):
        partes.pop()
    return ".".join(partes) or "(raiz)"


def _imports_python(conteudo: str) -> list[list[str]]:
    """Cada import vira uma lista de candidatos (do mais específico ao geral)."""
    try:
        arvore = ast.parse(conteudo)
    except SyntaxError:
        return []
    saida: list[list[str]] = []
    for no in ast.walk(arvore):
        if isinstance(no, ast.Import):
            for alias in no.names:
                saida.append([alias.name])
        elif isinstance(no, ast.ImportFrom):
            modulo = no.module or ""
            prefixo = "." * no.level + modulo
            candidatos = []
            for alias in no.names:
                if alias.name != "*":
                    candidatos.append((prefixo + "." + alias.name).strip(".")
                                      if modulo or no.level else alias.name)
            if prefixo.strip("."):
                candidatos.append(prefixo)
            if candidatos:
                saida.append(candidatos)
    return saida


_RE_JS = [
    re.compile(r"""(?:import|export)\s[^'"]*?\bfrom\s*['"]([^'"]+)['"]"""),
    re.compile(r"""\bimport\s*['"]([^'"]+)['"]"""),
    re.compile(r"""\bimport\s*\(\s*['"]([^'"]+)['"]\s*\)"""),
    re.compile(r"""\brequire\s*\(\s*['"]([^'"]+)['"]\s*\)"""),
]


def _imports_js(caminho: str, conteudo: str) -> list[list[str]]:
    saida, vistos = [], set()
    for regex in _RE_JS:
        for m in regex.finditer(conteudo):
            bruto = m.group(1)
            if bruto in vistos:
                continue
            vistos.add(bruto)
            if bruto.startswith("."):
                # Resolve ./api e ../lib/util em relação à pasta do arquivo.
                pasta = os.path.dirname(caminho.replace("\\", "/"))
                alvo = os.path.normpath(os.path.join(pasta, bruto)).replace("\\", "/")
                saida.append([nome_modulo(alvo)])
            else:
                saida.append([bruto.replace("/", ".").lstrip("@")])
    return saida


_RE_GO_BLOCO = re.compile(r"\bimport\s*\((.*?)\)", re.S)
_RE_GO_LINHA = re.compile(r"""^\s*(?:[\w.]+\s+)?"([^"]+)"\s*$""", re.M)
_RE_GO_UNICO = re.compile(r"""\bimport\s+(?:[\w.]+\s+)?"([^"]+)\"""")


def _imports_go(conteudo: str) -> list[list[str]]:
    saida, vistos = [], set()
    trechos = _RE_GO_BLOCO.findall(conteudo)
    brutos = [m for t in trechos for m in _RE_GO_LINHA.findall(t)]
    brutos += _RE_GO_UNICO.findall(_RE_GO_BLOCO.sub("", conteudo))
    for bruto in brutos:
        if bruto not in vistos:
            vistos.add(bruto)
            saida.append([bruto.replace("/", ".")])
    return saida


def extrair_imports(caminho: str, conteudo: str) -> list[list[str]]:
    """Imports de um arquivo, como listas de candidatos a módulo."""
    ext = os.path.splitext(caminho)[1].lower()
    if ext == ".py":
        return _imports_python(conteudo)
    if ext == ".go":
        return _imports_go(conteudo)
    if ext in EXTENSOES:
        return _imports_js(caminho, conteudo)
    return []


def _resolver(candidatos: list[str], modulos: set[str], origem: str) -> str | None:
    for cand in candidatos:
        cand = cand.strip(".")
        if not cand:
            continue
        if cand in modulos and cand != origem:
            return cand
        # 'estoque' casa com 'loja.estoque'; 'loja.estoque' casa com 'estoque'.
        casam = [m for m in modulos
                 if m != origem and (m.endswith("." + cand) or cand.endswith("." + m))]
        if casam:
            return sorted(casam, key=lambda m: (len(m), m))[0]
    return None


def _scc(nos: list[str], arestas: dict[str, list[str]]) -> list[list[str]]:
    """Componentes fortemente conexos (Tarjan), determinísticos."""
    indice, baixo, pilha, na_pilha, resultado = {}, {}, [], set(), []
    contador = [0]

    def forte(v: str) -> None:
        indice[v] = contador[0]
        baixo[v] = contador[0]
        contador[0] += 1
        pilha.append(v)
        na_pilha.add(v)
        for w in arestas.get(v, []):
            if w not in indice:
                forte(w)
                baixo[v] = min(baixo[v], baixo[w])
            elif w in na_pilha:
                baixo[v] = min(baixo[v], indice[w])
        if baixo[v] == indice[v]:
            comp = []
            while True:
                w = pilha.pop()
                na_pilha.discard(w)
                comp.append(w)
                if w == v:
                    break
            resultado.append(sorted(comp))

    for v in nos:
        if v not in indice:
            forte(v)
    return sorted(resultado)


def _ciclo_no_componente(comp: list[str], arestas: dict[str, list[str]]) -> list[str]:
    """Um caminho de ciclo dentro do componente, começando no menor nome."""
    dentro = set(comp)
    inicio = comp[0]
    caminho: list[str] = []

    def dfs(v: str) -> bool:
        caminho.append(v)
        for w in arestas.get(v, []):
            if w not in dentro:
                continue
            if w == inicio and len(caminho) > 1:
                return True
            if w not in caminho and dfs(w):
                return True
        caminho.pop()
        return False

    dfs(inicio)
    return caminho + [inicio] if caminho else comp


def analisar(arquivos: list[dict]) -> dict:
    """Analisa [{caminho, conteudo}] e devolve o grafo medido da arquitetura."""
    infos: dict[str, dict] = {}
    for arq in arquivos:
        caminho = str(arq.get("caminho", "")).replace("\\", "/")
        conteudo = str(arq.get("conteudo", ""))
        ext = os.path.splitext(caminho)[1].lower()
        if ext not in EXTENSOES or not caminho:
            continue
        nome = nome_modulo(caminho)
        infos[nome] = {
            "nome": nome,
            "caminho": caminho,
            "linguagem": EXTENSOES[ext],
            "linhas": conteudo.count("\n") + (1 if conteudo and not conteudo.endswith("\n") else 0),
            "_imports": extrair_imports(caminho, conteudo),
        }
    nomes = sorted(infos)
    conjunto = set(nomes)
    ligacoes: list[dict] = []
    externos: set[str] = set()
    arestas: dict[str, list[str]] = {n: [] for n in nomes}
    for nome in nomes:
        for candidatos in infos[nome]["_imports"]:
            alvo = _resolver(candidatos, conjunto, nome)
            if alvo is None:
                externos.add(candidatos[0].strip("."))
            elif alvo not in arestas[nome]:
                arestas[nome].append(alvo)
                ligacoes.append({"de": nome, "para": alvo})
    for nome in nomes:
        arestas[nome].sort()
    ligacoes.sort(key=lambda e: (e["de"], e["para"]))

    fan_in = {n: 0 for n in nomes}
    for e in ligacoes:
        fan_in[e["para"]] += 1

    componentes = _scc(nomes, arestas)
    ciclos = [_ciclo_no_componente(c, arestas) for c in componentes if len(c) > 1]
    em_ciclo = {n for c in componentes if len(c) > 1 for n in c}

    # Camadas: maior caminho no grafo condensado (SCC vira um nó só).
    comp_de = {n: i for i, c in enumerate(componentes) for n in c}
    camada_comp: dict[int, int] = {}

    def camada(i: int) -> int:
        if i not in camada_comp:
            deps = {comp_de[w] for n in componentes[i] for w in arestas[n]
                    if comp_de[w] != i}
            camada_comp[i] = 0 if not deps else 1 + max(camada(d) for d in deps)
        return camada_comp[i]

    modulos = []
    for nome in nomes:
        info = infos[nome]
        modulos.append({
            "nome": nome,
            "caminho": info["caminho"],
            "linguagem": info["linguagem"],
            "linhas": info["linhas"],
            "fan_in": fan_in[nome],
            "fan_out": len(arestas[nome]),
            "camada": camada(comp_de[nome]),
            "em_ciclo": nome in em_ciclo,
            "orfao": fan_in[nome] == 0 and not arestas[nome],
            "depende_de": arestas[nome],
            "usado_por": sorted(e["de"] for e in ligacoes if e["para"] == nome),
        })

    centrais = sorted(
        (m for m in modulos if m["fan_in"] >= 2),
        key=lambda m: (-(m["fan_in"] + m["fan_out"]), m["nome"]))
    linguagens: dict[str, int] = {}
    for m in modulos:
        linguagens[m["linguagem"]] = linguagens.get(m["linguagem"], 0) + 1

    return {
        "modulos": modulos,
        "arestas": ligacoes,
        "ciclos": ciclos,
        "externos": sorted(externos),
        "resumo": {
            "modulos": len(modulos),
            "arestas": len(ligacoes),
            "ciclos": len(ciclos),
            "camadas": (max((m["camada"] for m in modulos), default=-1) + 1),
            "orfaos": [m["nome"] for m in modulos if m["orfao"]],
            "raizes": [m["nome"] for m in modulos
                       if m["fan_in"] == 0 and m["fan_out"] > 0],
            "centrais": [m["nome"] for m in centrais],
            "externos": len(externos),
            "linhas": sum(m["linhas"] for m in modulos),
            "linguagens": dict(sorted(linguagens.items())),
        },
    }


def ler_pasta(pasta: str | Path) -> list[dict]:
    """Lê os fontes de uma pasta (recursivo), caminhos relativos ordenados."""
    raiz = Path(pasta)
    arquivos = []
    for caminho in sorted(raiz.rglob("*")):
        if not caminho.is_file() or caminho.suffix.lower() not in EXTENSOES:
            continue
        rel = caminho.relative_to(raiz)
        if any(parte in IGNORAR_PASTAS or parte.startswith(".")
               for parte in rel.parts[:-1]):
            continue
        arquivos.append({
            "caminho": rel.as_posix(),
            "conteudo": caminho.read_text(encoding="utf-8", errors="replace"),
        })
    return arquivos


def pasta_exemplo() -> Path:
    return Path(__file__).resolve().parents[2] / "exemplo"


def demo() -> dict:
    """Grafo do projeto de exemplo em exemplo/ (determinístico, offline)."""
    return analisar(ler_pasta(pasta_exemplo()))


def _esc(texto: str) -> str:
    return (texto.replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def diagrama_svg(grafo: dict) -> str:
    """Diagrama SVG em camadas: caixas por camada, setas = imports."""
    modulos = grafo["modulos"]
    por_camada: dict[int, list[dict]] = {}
    for m in modulos:
        por_camada.setdefault(m["camada"], []).append(m)
    n_camadas = max(por_camada, default=-1) + 1
    maior = max((len(v) for v in por_camada.values()), default=0)
    larg_caixa, alt_caixa, dx, dy = 190, 44, 250, 74
    largura = 60 + max(n_camadas, 1) * dx
    altura = 130 + max(maior, 1) * dy
    pos: dict[str, tuple[float, float]] = {}
    for camada_n, lista in por_camada.items():
        for i, m in enumerate(sorted(lista, key=lambda x: x["nome"])):
            # Camada alta (quem depende) à esquerda; folhas (camada 0) à direita.
            pos[m["nome"]] = (40 + (n_camadas - 1 - camada_n) * dx, 100 + i * dy)
    em_ciclo = {(e["de"], e["para"]) for e in grafo["arestas"]
                if any(e["de"] in c and e["para"] in c for c in grafo["ciclos"])}
    partes = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{largura}" height="{altura}" '
        f'viewBox="0 0 {largura} {altura}" font-family="monospace">',
        f'<rect width="{largura}" height="{altura}" fill="#f4ecd8"/>',
        '<text x="40" y="42" font-size="22" fill="#3d2c17">ARA 725 · Arquitetura Visual</text>',
        f'<text x="40" y="66" font-size="13" fill="#6b5636">'
        f'{grafo["resumo"]["modulos"]} módulos · {grafo["resumo"]["arestas"]} imports · '
        f'{grafo["resumo"]["ciclos"]} ciclo(s) · {grafo["resumo"]["camadas"]} camadas '
        f'(seta = importa; vermelho tracejado = ciclo)</text>',
        '<defs><marker id="seta" markerWidth="8" markerHeight="8" refX="7" refY="3" '
        'orient="auto"><path d="M0,0 L8,3 L0,6 z" fill="#6b5636"/></marker>'
        '<marker id="seta-ciclo" markerWidth="8" markerHeight="8" refX="7" refY="3" '
        'orient="auto"><path d="M0,0 L8,3 L0,6 z" fill="#b3392e"/></marker></defs>',
    ]
    for camada_n in range(n_camadas):
        x = 40 + (n_camadas - 1 - camada_n) * dx
        partes.append(f'<text x="{x}" y="90" font-size="12" fill="#6b5636">'
                      f'camada {camada_n}</text>')
    for e in grafo["arestas"]:
        x1, y1 = pos[e["de"]]
        x2, y2 = pos[e["para"]]
        ciclo = (e["de"], e["para"]) in em_ciclo
        cor = "#b3392e" if ciclo else "#8a7350"
        traco = ' stroke-dasharray="6 4"' if ciclo else ""
        marcador = "seta-ciclo" if ciclo else "seta"
        # Seta do centro direito de quem importa até a esquerda do importado;
        # quando volta (ciclo), curva por baixo para não cruzar as caixas.
        if x2 > x1:
            d = (f'M{x1 + larg_caixa:.1f},{y1 + alt_caixa / 2:.1f} '
                 f'C{x1 + larg_caixa + 30:.1f},{y1 + alt_caixa / 2:.1f} '
                 f'{x2 - 30:.1f},{y2 + alt_caixa / 2:.1f} {x2:.1f},{y2 + alt_caixa / 2:.1f}')
        else:
            meio_y = max(y1, y2) + alt_caixa + 26
            d = (f'M{x1 + larg_caixa / 2:.1f},{y1 + alt_caixa:.1f} '
                 f'C{x1 + larg_caixa / 2:.1f},{meio_y:.1f} '
                 f'{x2 + larg_caixa / 2:.1f},{meio_y:.1f} '
                 f'{x2 + larg_caixa / 2:.1f},{y2 + alt_caixa:.1f}')
        partes.append(f'<path d="{d}" fill="none" stroke="{cor}" stroke-width="1.6"{traco} '
                      f'marker-end="url(#{marcador})"/>')
    for m in modulos:
        x, y = pos[m["nome"]]
        borda = "#b3392e" if m["em_ciclo"] else "#6b5636"
        fundo = "#f7ddd6" if m["em_ciclo"] else ("#e8e2cf" if m["orfao"] else "#fdf8ea")
        partes.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{larg_caixa}" height="{alt_caixa}" rx="5" '
            f'fill="{fundo}" stroke="{borda}" stroke-width="1.6"/>'
            f'<text x="{x + 10:.1f}" y="{y + 19:.1f}" font-size="13" fill="#3d2c17">'
            f'{_esc(m["nome"])}</text>'
            f'<text x="{x + 10:.1f}" y="{y + 36:.1f}" font-size="11" fill="#6b5636">'
            f'{_esc(m["linguagem"])} · fan-in {m["fan_in"]} · fan-out {m["fan_out"]}</text>')
    partes.append("</svg>")
    return "\n".join(partes) + "\n"
