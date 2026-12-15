# ARA 725 · Arquitetura Visual

![Demo do ARA 725: maquete de cidade com prédios-módulos e pontes de import](assets/demo.gif)

<img src="assets/logo.svg" width="96" alt="Logo do ARA 725: prédios de maquete ligados por pontes">

**Diagramas vivos do código: sua arquitetura vira uma maquete de cidade —
cada prédio é um módulo, cada ponte é um import.**

O ARA 725 lê o código-fonte na sua máquina (Python pela AST da stdlib,
JavaScript/TypeScript e Go por expressões regulares), monta o grafo de
imports entre os módulos e mede a arquitetura de verdade: quem depende de
quem, onde estão os **ciclos de import**, quantas **camadas** o sistema tem,
quais módulos são **centrais** (fan-in alto), quais são **raízes** e quais
ficaram **órfãos**. Tudo local e privado: nada do seu código sai da máquina,
sem nuvem, sem dependências — só a biblioteca padrão do Python.

## O que ele faz

- **Grafo de imports real** — `import`, `from x import y` e imports relativos
  em Python; `import … from`, `import` dinâmico e `require` em JS/TS;
  blocos `import (…)` em Go. Imports que não resolvem para um módulo do
  projeto são listados como externos (ex.: `json`, `fmt`).
- **Ciclos** — detectados por componentes fortemente conexos (Tarjan), com o
  caminho do ciclo impresso para você saber qual ponte quebrar.
- **Camadas topológicas** — camada 0 são as folhas (não importam ninguém do
  projeto); quem importa sobe de camada. Módulos num mesmo ciclo dividem a
  camada do componente.
- **Fan-in / fan-out, centrais, raízes e órfãos** — as medidas clássicas de
  acoplamento, por módulo.
- **Diagrama SVG em camadas** gerado pelo próprio código, com as pontes do
  ciclo em vermelho tracejado.
- **Maquete de cidade interativa** — prédios mais altos são os mais
  conectados; clicar num prédio acende as pontes dele e mostra a placa do
  módulo; dá para colar arquivos de outro projeto e levantar outra cidade.

## Demo (valores conferidos)

`./bin/ara725 demo` analisa o projeto em [`exemplo/`](exemplo/) — uma loja
em Python, uma vitrine em TypeScript e um serviço em Go que importam uns aos
outros, com um ciclo proposital:

```
módulos: 12 · imports internos: 12 · camadas: 4 · linhas: 100
linguagens: Go 1, Python 8, TypeScript 3
ciclos de import: loja.notificacoes -> loja.pedidos -> loja.pagamentos -> loja.notificacoes
módulos centrais (fan-in >= 2): loja.estoque, loja.pedidos, loja.catalogo, web.ui
raízes: loja.relatorio, servico.main, web.app
órfãos: loja, loja.texto
imports externos: 2 (fmt, json)
```

Ou seja: `loja.estoque` é o prédio mais procurado da cidade (fan-in 3 —
pedidos, relatório e o serviço Go dependem dele), e o ciclo
notificações → pedidos → pagamentos é a ponte que um arquiteto mandaria
demolir primeiro.

![Print da maquete: 12 prédios-módulos em 4 avenidas-camadas, pontes do ciclo em vermelho](assets/print.png)

![Diagrama SVG em camadas gerado pelo próprio ARA 725](assets/grafico.svg)

## Como rodar

Requer Python 3.10+ (só stdlib). Sem instalar nada:

```bash
./bin/ara725 demo                 # grafo do projeto em exemplo/
./bin/ara725 grafo ~/meu-projeto  # analisa uma pasta sua (recursivo)
./bin/ara725 grafo ~/meu-projeto --json --svg arquitetura.svg
./bin/ara725 ciclos ~/meu-projeto # só os ciclos de import
./bin/ara725 grafico              # regenera assets/grafico.svg (diagrama da demo)
./bin/ara725 serve                # maquete web em http://127.0.0.1:7250
./bin/ara725 --help
```

Pastas `node_modules`, `__pycache__`, `.git`, `dist`, `build` e `vendor`
são ignoradas na leitura recursiva.

## Interface web

`./bin/ara725 serve` sobe a maquete em **http://127.0.0.1:7250** (só
localhost). A cidade nasce com o projeto de exemplo: avenidas são as
camadas (camada alta à esquerda, folhas à direita), a altura de cada prédio
é fan-in + fan-out, as janelinhas acesas contam as conexões e as pontes
vermelhas tracejadas formam o ciclo. Clique num prédio para destacar os
vizinhos e ler a placa (camada, fan-in/out, dependências e dependentes), use
**Destacar o ciclo** para apagar o resto da cidade, ou cole arquivos
separados por `=== caminho.py ===` para analisar outro projeto sem sair da
página.

## API JSON (local)

| Rota | O que devolve |
| --- | --- |
| `GET /` | a maquete de cidade |
| `GET /api/health` | `{"ok": true, "agente": "ARA 725 Arquitetura Visual", "porta": 7250}` |
| `GET /api/demo` | grafo completo do projeto em `exemplo/` |
| `POST /api/grafo` | analisa `{"arquivos": [{"caminho": "loja/pedidos.py", "conteudo": "…"}]}` |

A resposta do grafo traz `modulos` (nome, caminho, linguagem, linhas,
fan-in, fan-out, camada, `em_ciclo`, `orfao`, `depende_de`, `usado_por`),
`arestas`, `ciclos`, `externos` e um `resumo` com os totais.

## Testes

```bash
python3 -m unittest discover -s tests -v   # ou: make test
make check                                  # testes + demo + grafico
```

São 20 testes cobrindo os parsers de import (Python/JS/TS/Go), o grafo da
demo com valores exatos, ciclos, camadas, o SVG determinístico, a CLI e o
servidor (health, demo, POST de análise e erro de JSON inválido). O CI
(GitHub Actions, ubuntu-24.04, Python 3.12) roda os testes, a demo e confere
o `grafico.svg` byte a byte — tudo offline.

## Estrutura

```
bin/ara725                  lançador executável
src/arquitetura/core.py     parsers de import, grafo, ciclos, camadas, SVG
src/arquitetura/cli.py      demo / grafico / grafo / ciclos / serve
src/arquitetura/server.py   servidor local 127.0.0.1:7250
src/arquitetura/web.py      maquete de cidade (HTML/CSS/JS inline)
exemplo/                    loja Python + vitrine TS + serviço Go (demo)
tests/                      unittest do núcleo, da CLI e do servidor
tools/make_assets.py        gera print.png e demo.gif com PIL
assets/                     logo.svg, print.png, demo.gif, grafico.svg
```

## Privacidade

Local e privado por desenho: o ARA 725 só lê os arquivos que você apontar,
não faz nenhuma chamada de rede externa, não tem telemetria e o servidor
escuta apenas em `127.0.0.1`. O código colado na interface é analisado na
sua máquina e não é gravado em disco.

## Licença

MIT © 2026 allyxzs — veja [LICENSE](LICENSE).
