# Changelog

## 1.0.0 — 2026-12-15

- Primeira versão do ARA 725 Arquitetura Visual: grafo de imports de código
  Python (AST), JavaScript/TypeScript e Go (regex), só com a stdlib e 100%
  local — módulos, arestas, ciclos por componentes fortemente conexos,
  camadas topológicas, fan-in/fan-out, módulos centrais, raízes e órfãos.
- Diagrama SVG em camadas gerado pelo próprio código (`grafico`), com as
  pontes do ciclo em vermelho tracejado.
- Interface de maquete de cidade em 127.0.0.1:7250: prédios-módulos com
  altura pelas conexões, pontes-imports clicáveis e análise de arquivos
  colados via `POST /api/grafo`.
- CLI `demo`/`grafico`/`grafo`/`ciclos`/`serve` e demo offline sobre o
  projeto em `exemplo/` (loja Python + vitrine TypeScript + serviço Go,
  com um ciclo de import proposital).
