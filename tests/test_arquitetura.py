import io
import json
import os
import sys
import tempfile
import threading
import unittest
import urllib.request
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from arquitetura import cli, core  # noqa: E402
from arquitetura.server import fazer_servidor  # noqa: E402


def arq(caminho, conteudo):
    return {"caminho": caminho, "conteudo": conteudo}


class TestImports(unittest.TestCase):
    def test_nome_modulo(self):
        self.assertEqual(core.nome_modulo("loja/pedidos.py"), "loja.pedidos")
        self.assertEqual(core.nome_modulo("loja/__init__.py"), "loja")
        self.assertEqual(core.nome_modulo("web/index.ts"), "web")

    def test_imports_python_ast(self):
        conteudo = ("import os\nimport loja.estoque as est\n"
                    "from loja import catalogo\nfrom . import texto\n")
        imports = core.extrair_imports("loja/pedidos.py", conteudo)
        self.assertIn(["os"], imports)
        self.assertIn(["loja.estoque"], imports)
        self.assertIn(["loja.catalogo", "loja"], imports)
        self.assertIn(["texto"], imports)

    def test_python_sintaxe_quebrada_nao_explode(self):
        self.assertEqual(core.extrair_imports("x.py", "def (:"), [])

    def test_imports_js_ts(self):
        conteudo = ("import { a } from './api';\nimport '../lib/util';\n"
                    "const fs = require('fs');\nconst m = await import('./lazy');\n"
                    "export { b } from './ui';\n")
        imports = core.extrair_imports("web/app.ts", conteudo)
        planos = [c[0] for c in imports]
        self.assertIn("web.api", planos)
        self.assertIn("lib.util", planos)
        self.assertIn("fs", planos)
        self.assertIn("web.lazy", planos)
        self.assertIn("web.ui", planos)

    def test_imports_go(self):
        conteudo = ('package main\nimport (\n\t"fmt"\n\t"loja/estoque"\n)\n'
                    'import alias "outro/pacote"\n')
        planos = [c[0] for c in core.extrair_imports("main.go", conteudo)]
        self.assertEqual(planos, ["fmt", "loja.estoque", "outro.pacote"])


class TestGrafo(unittest.TestCase):
    def test_demo_valores(self):
        g = core.demo()
        r = g["resumo"]
        self.assertEqual(r["modulos"], 12)
        self.assertEqual(r["arestas"], 12)
        self.assertEqual(r["ciclos"], 1)
        self.assertEqual(r["camadas"], 4)
        self.assertEqual(r["linguagens"], {"Go": 1, "Python": 8, "TypeScript": 3})
        self.assertEqual(r["orfaos"], ["loja", "loja.texto"])
        self.assertEqual(r["raizes"], ["loja.relatorio", "servico.main", "web.app"])
        self.assertEqual(r["centrais"],
                         ["loja.estoque", "loja.pedidos", "loja.catalogo", "web.ui"])
        self.assertEqual(g["externos"], ["fmt", "json"])

    def test_demo_ciclo_e_camadas(self):
        g = core.demo()
        self.assertEqual(g["ciclos"], [["loja.notificacoes", "loja.pedidos",
                                        "loja.pagamentos", "loja.notificacoes"]])
        camada = {m["nome"]: m["camada"] for m in g["modulos"]}
        self.assertEqual(camada["loja.catalogo"], 0)
        self.assertEqual(camada["loja.estoque"], 1)
        self.assertEqual(camada["loja.pedidos"], 2)
        self.assertEqual(camada["loja.relatorio"], 3)
        fan = {m["nome"]: (m["fan_in"], m["fan_out"]) for m in g["modulos"]}
        self.assertEqual(fan["loja.estoque"], (3, 1))
        self.assertEqual(fan["loja.pedidos"], (2, 2))

    def test_sem_ciclo(self):
        g = core.analisar([arq("a.py", "import b\n"), arq("b.py", "X = 1\n")])
        self.assertEqual(g["ciclos"], [])
        self.assertEqual(g["resumo"]["camadas"], 2)

    def test_relativo_e_externo(self):
        g = core.analisar([
            arq("pkg/a.py", "from . import b\nimport requests\n"),
            arq("pkg/b.py", "X = 1\n"),
        ])
        self.assertEqual(g["arestas"], [{"de": "pkg.a", "para": "pkg.b"}])
        self.assertEqual(g["externos"], ["requests"])

    def test_ignora_extensao_desconhecida_e_autoimport(self):
        g = core.analisar([arq("a.py", "import a\n"), arq("nota.txt", "import a\n")])
        self.assertEqual(g["resumo"]["modulos"], 1)
        self.assertEqual(g["arestas"], [])
        self.assertTrue(g["modulos"][0]["orfao"])

    def test_diagrama_svg_deterministico(self):
        svg1 = core.diagrama_svg(core.demo())
        svg2 = core.diagrama_svg(core.demo())
        self.assertEqual(svg1, svg2)
        self.assertIn("loja.pedidos", svg1)
        self.assertIn("stroke-dasharray", svg1)  # pontes do ciclo
        self.assertTrue(svg1.startswith("<svg"))


class TestCli(unittest.TestCase):
    def _rodar(self, argv):
        saida = io.StringIO()
        with redirect_stdout(saida):
            codigo = cli.main(argv)
        return codigo, saida.getvalue()

    def test_demo_cli(self):
        codigo, saida = self._rodar(["demo"])
        self.assertEqual(codigo, 0)
        self.assertIn("módulos: 12", saida)
        self.assertIn("loja.notificacoes -> loja.pedidos", saida)

    def test_grafico_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            destino = os.path.join(tmp, "g.svg")
            codigo, _ = self._rodar(["grafico", destino])
            self.assertEqual(codigo, 0)
            self.assertEqual(Path(destino).read_text(encoding="utf-8"),
                             core.diagrama_svg(core.demo()))

    def test_grafo_e_ciclos_pasta(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "a.py").write_text("import b\n")
            Path(tmp, "b.py").write_text("import a\n")
            codigo, saida = self._rodar(["grafo", tmp, "--json"])
            self.assertEqual(codigo, 0)
            dados = json.loads(saida)
            self.assertEqual(dados["resumo"]["ciclos"], 1)
            codigo, saida = self._rodar(["ciclos", tmp])
            self.assertEqual(codigo, 0)
            self.assertIn("a -> b -> a", saida)

    def test_pasta_inexistente(self):
        codigo, _ = self._rodar(["grafo", "/nao/existe/mesmo"])
        self.assertEqual(codigo, 2)

    def test_version(self):
        with self.assertRaises(SystemExit) as ctx:
            with redirect_stdout(io.StringIO()):
                cli.main(["--version"])
        self.assertEqual(ctx.exception.code, 0)


class TestServidor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.servidor = fazer_servidor(0)
        cls.porta = cls.servidor.server_address[1]
        cls.fio = threading.Thread(target=cls.servidor.serve_forever, daemon=True)
        cls.fio.start()

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()
        cls.servidor.server_close()

    def _get(self, rota):
        with urllib.request.urlopen(f"http://127.0.0.1:{self.porta}{rota}",
                                    timeout=5) as resp:
            return resp.status, resp.read().decode("utf-8")

    def test_health_e_pagina(self):
        status, corpo = self._get("/api/health")
        self.assertEqual(status, 200)
        self.assertTrue(json.loads(corpo)["ok"])
        status, corpo = self._get("/")
        self.assertEqual(status, 200)
        self.assertIn("maquete", corpo)

    def test_demo_api(self):
        status, corpo = self._get("/api/demo")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(corpo)["resumo"]["modulos"], 12)

    def test_post_grafo(self):
        pedido = urllib.request.Request(
            f"http://127.0.0.1:{self.porta}/api/grafo",
            data=json.dumps({"arquivos": [
                arq("x.py", "import y\n"), arq("y.py", "import x\n")]}).encode(),
            headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(pedido, timeout=5) as resp:
            dados = json.loads(resp.read().decode("utf-8"))
        self.assertEqual(dados["resumo"]["ciclos"], 1)

    def test_post_invalido(self):
        pedido = urllib.request.Request(
            f"http://127.0.0.1:{self.porta}/api/grafo",
            data=b'{"arquivos": 42}',
            headers={"Content-Type": "application/json"}, method="POST")
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(pedido, timeout=5)
        self.assertEqual(ctx.exception.code, 400)


if __name__ == "__main__":
    unittest.main()
