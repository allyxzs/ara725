"""CLI do ARA 725: demo, grafico, grafo, ciclos e serve."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__, core

PORTA = 7250


def _imprimir(grafo: dict, titulo: str) -> None:
    r = grafo["resumo"]
    print(f"ARA 725 · Arquitetura Visual — {titulo}")
    print(f"módulos: {r['modulos']} · imports internos: {r['arestas']} · "
          f"camadas: {r['camadas']} · linhas: {r['linhas']}")
    print("linguagens: " + ", ".join(f"{k} {v}" for k, v in r["linguagens"].items()))
    print("\nprédios da maquete (camada · fan-in/fan-out):")
    for m in sorted(grafo["modulos"], key=lambda x: (-x["camada"], x["nome"])):
        marcas = []
        if m["em_ciclo"]:
            marcas.append("NO CICLO")
        if m["orfao"]:
            marcas.append("órfão")
        sufixo = "  [" + ", ".join(marcas) + "]" if marcas else ""
        print(f"  camada {m['camada']}  {m['nome']:<22} {m['linguagem']:<10} "
              f"fan-in {m['fan_in']} · fan-out {m['fan_out']}{sufixo}")
    print("\npontes (quem importa quem):")
    for e in grafo["arestas"]:
        print(f"  {e['de']} -> {e['para']}")
    if grafo["ciclos"]:
        print("\nciclos de import (quebre uma destas pontes):")
        for ciclo in grafo["ciclos"]:
            print("  " + " -> ".join(ciclo))
    else:
        print("\nciclos de import: nenhum — a cidade respira.")
    print(f"\nmódulos centrais (fan-in >= 2): {', '.join(r['centrais']) or '—'}")
    print(f"raízes (ninguém importa, importam outros): {', '.join(r['raizes']) or '—'}")
    print(f"órfãos (sem ponte nenhuma): {', '.join(r['orfaos']) or '—'}")
    print(f"imports externos (fora do grafo): {r['externos']}"
          + (f" ({', '.join(grafo['externos'])})" if grafo["externos"] else ""))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="ara725",
        description="ARA 725 Arquitetura Visual — diagramas vivos do código, "
                    "100% local (Python/JS/TS/Go, só stdlib).")
    parser.add_argument("--version", action="version",
                        version=f"ara725 {__version__}")
    sub = parser.add_subparsers(dest="comando")
    sub.add_parser("demo", help="grafo do projeto em exemplo/ (offline)")
    p_grafico = sub.add_parser("grafico", help="diagrama SVG do grafo da demo")
    p_grafico.add_argument("arquivo", nargs="?", default="assets/grafico.svg")
    p_grafo = sub.add_parser("grafo", help="analisa os imports de uma pasta sua")
    p_grafo.add_argument("pasta")
    p_grafo.add_argument("--json", action="store_true", help="saída em JSON")
    p_grafo.add_argument("--svg", metavar="ARQUIVO",
                         help="também grava o diagrama SVG neste arquivo")
    p_ciclos = sub.add_parser("ciclos", help="só os ciclos de import de uma pasta")
    p_ciclos.add_argument("pasta")
    p_serve = sub.add_parser("serve", help=f"maquete web em 127.0.0.1:{PORTA}")
    p_serve.add_argument("--port", type=int, default=PORTA)
    args = parser.parse_args(argv)

    if args.comando in (None, "demo"):
        _imprimir(core.demo(), "demo (exemplo/)")
        return 0
    if args.comando == "grafico":
        destino = Path(args.arquivo)
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(core.diagrama_svg(core.demo()), encoding="utf-8")
        print(f"diagrama gravado em {destino}")
        return 0
    if args.comando in ("grafo", "ciclos"):
        pasta = Path(args.pasta)
        if not pasta.is_dir():
            print(f"erro: pasta não encontrada: {pasta}", file=sys.stderr)
            return 2
        grafo = core.analisar(core.ler_pasta(pasta))
        if args.comando == "ciclos":
            if grafo["ciclos"]:
                for ciclo in grafo["ciclos"]:
                    print(" -> ".join(ciclo))
            else:
                print("nenhum ciclo de import.")
            return 0
        if args.svg:
            Path(args.svg).write_text(core.diagrama_svg(grafo), encoding="utf-8")
        if args.json:
            print(json.dumps(grafo, ensure_ascii=False, indent=2))
        else:
            _imprimir(grafo, str(pasta))
        return 0
    if args.comando == "serve":
        from .server import serve
        serve(args.port)
        return 0
    parser.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
