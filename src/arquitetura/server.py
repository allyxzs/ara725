"""Servidor local do ARA 725 (só 127.0.0.1, só stdlib)."""
from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

from . import core
from .web import PAGINA

PORTA = 7250
LIMITE_CORPO = 2_000_000


def fazer_handler():
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):  # silêncio no terminal
            pass

        def _enviar(self, codigo, corpo, tipo="application/json; charset=utf-8"):
            dados = corpo.encode("utf-8") if isinstance(corpo, str) else corpo
            self.send_response(codigo)
            self.send_header("Content-Type", tipo)
            self.send_header("Content-Length", str(len(dados)))
            self.end_headers()
            self.wfile.write(dados)

        def _json(self, codigo, obj):
            self._enviar(codigo, json.dumps(obj, ensure_ascii=False))

        def do_GET(self):
            caminho = urlparse(self.path).path
            if caminho == "/":
                self._enviar(200, PAGINA, "text/html; charset=utf-8")
            elif caminho == "/api/health":
                self._json(200, {"ok": True, "agente": "ARA 725 Arquitetura Visual",
                                 "porta": PORTA})
            elif caminho == "/api/demo":
                self._json(200, core.demo())
            else:
                self._json(404, {"erro": "rota não encontrada"})

        def do_POST(self):
            caminho = urlparse(self.path).path
            if caminho != "/api/grafo":
                self._json(404, {"erro": "rota não encontrada"})
                return
            try:
                tamanho = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                tamanho = 0
            if tamanho <= 0 or tamanho > LIMITE_CORPO:
                self._json(413, {"erro": "corpo vazio ou grande demais"})
                return
            try:
                dados = json.loads(self.rfile.read(tamanho).decode("utf-8"))
                arquivos = dados["arquivos"]
                if not isinstance(arquivos, list) or not all(
                        isinstance(a, dict) and "caminho" in a and "conteudo" in a
                        for a in arquivos):
                    raise ValueError("arquivos deve ser [{caminho, conteudo}]")
            except (ValueError, KeyError, UnicodeDecodeError) as exc:
                self._json(400, {"erro": f"JSON inválido: {exc}"})
                return
            self._json(200, core.analisar(arquivos))

    return Handler


def fazer_servidor(porta: int = PORTA) -> ThreadingHTTPServer:
    return ThreadingHTTPServer(("127.0.0.1", porta), fazer_handler())


def serve(porta: int = PORTA) -> None:
    servidor = fazer_servidor(porta)
    print(f"ARA 725 Arquitetura Visual em http://127.0.0.1:{porta} (Ctrl+C para parar)")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        servidor.server_close()
