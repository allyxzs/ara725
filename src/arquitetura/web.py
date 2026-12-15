"""Maquete de cidade do ARA 725: prédios-módulos e pontes de import.

HTML/CSS/JS inline, sem CDN nem fonte externa. A cidade é desenhada em SVG
a partir do JSON da API local: altura do prédio = fan-in + fan-out, pontes
curvas = imports (vermelhas tracejadas = ciclo), clicar num prédio acende
os vizinhos e mostra a placa do módulo.
"""

PAGINA = r"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ARA 725 · Arquitetura Visual — maquete da cidade-código</title>
<style>
  * { box-sizing: border-box; }
  body { margin:0; background:#2e2620; color:#3d2c17;
         font-family: Georgia, "Times New Roman", serif; }
  .mesa { max-width:1180px; margin:0 auto; padding:22px 18px 34px; }
  .placa { display:inline-block; background:linear-gradient(180deg,#d8b96a,#b8933f);
           border:2px solid #7d6125; border-radius:4px; padding:10px 22px 12px;
           box-shadow:0 3px 0 #191310, inset 0 1px 0 #f4e3ae; }
  .placa h1 { margin:0; font-size:26px; letter-spacing:.14em; text-transform:uppercase;
              color:#3a2c10; }
  .placa p { margin:2px 0 0; font-style:italic; color:#5c4718; font-size:14px; }
  .resumo { color:#e8dcc0; font-family:"Courier New",monospace; font-size:14px;
            margin:14px 2px 10px; }
  .resumo b { color:#f0c96a; }
  .tabuleiro { background:#7a9a5b; border:14px solid #8a6b42; border-radius:6px;
               box-shadow:0 10px 28px rgba(0,0,0,.55), inset 0 0 0 3px #6d5433;
               overflow-x:auto; }
  svg { display:block; width:100%; height:auto; min-width:760px; }
  .predio { cursor:pointer; }
  .predio:focus { outline:none; }
  .predio:focus .frente { stroke:#fff2c4; stroke-width:3; }
  .apagado { opacity:.16; }
  .ponte { fill:none; stroke:#5d4a2a; stroke-width:2.4; }
  .ponte.ciclo { stroke:#b3392e; stroke-dasharray:7 5; }
  .ponte.acesa { stroke:#f0c96a; stroke-width:4; }
  .rotulo { font-family:"Courier New",monospace; font-size:12.5px; fill:#2c2113;
            text-anchor:middle; paint-order:stroke; stroke:#e9e2c8; stroke-width:3; }
  .avenida { font-family:"Courier New",monospace; font-size:12px; fill:#f4ecd8;
             text-anchor:middle; letter-spacing:.2em; }
  .banco { display:flex; gap:18px; flex-wrap:wrap; margin-top:18px; }
  .ficha { flex:1 1 340px; background:#f4ecd8; border:1px solid #b8a678;
           border-radius:3px; padding:14px 18px; box-shadow:0 4px 14px rgba(0,0,0,.4); }
  .ficha h2 { margin:0 0 8px; font-size:16px; letter-spacing:.1em;
              text-transform:uppercase; border-bottom:2px solid #b8933f;
              padding-bottom:5px; }
  .ficha p, .ficha li { font-size:14.5px; line-height:1.5; }
  .ficha ul { margin:6px 0; padding-left:20px; }
  .ficha code { font-family:"Courier New",monospace; background:#e8ddba;
                padding:0 4px; border-radius:2px; }
  textarea { width:100%; height:130px; font-family:"Courier New",monospace;
             font-size:12.5px; background:#fffdf4; border:1px solid #b8a678;
             border-radius:3px; padding:8px; color:#3d2c17; }
  button { font-family:Georgia,serif; font-size:14px; cursor:pointer;
           background:#8a6b42; color:#fdf6e0; border:2px solid #5d4525;
           border-radius:4px; padding:7px 16px; margin:8px 8px 0 0;
           box-shadow:0 3px 0 #3a2a14; }
  button:active { transform:translateY(2px); box-shadow:0 1px 0 #3a2a14; }
  .alerta { color:#b3392e; font-weight:bold; }
  footer { color:#a8946f; font-size:13px; font-style:italic; margin-top:20px; }
</style>
</head>
<body>
<div class="mesa">
  <div class="placa">
    <h1>ARA 725 · Arquitetura Visual</h1>
    <p>maquete da cidade-código — cada prédio é um módulo, cada ponte é um import</p>
  </div>
  <p class="resumo" id="resumo">levantando a maquete…</p>
  <div class="tabuleiro"><svg id="cidade" viewBox="0 0 1120 560" role="img"
       aria-label="Maquete de cidade com prédios-módulos ligados por pontes"></svg></div>

  <div class="banco">
    <section class="ficha">
      <div id="detalhe">
      <h2>Placa do prédio</h2>
      <p>Clique num prédio da maquete para acender as pontes dele e ler a placa:
         camada, fan-in, fan-out, de quem depende e quem depende dele.
         Prédios mais altos são os mais conectados; pontes vermelhas tracejadas
         formam um <span class="alerta">ciclo de import</span>.</p>
      </div>
      <button id="btn-ciclo" type="button">Destacar o ciclo</button>
      <button id="btn-demo" type="button">Voltar à cidade de exemplo</button>
    </section>
    <section class="ficha">
      <h2>Levantar outra cidade</h2>
      <p>Cole arquivos separados por linhas <code>=== caminho.py ===</code>
         (Python, JS/TS ou Go). A análise roda aqui mesmo, na sua máquina —
         nada é enviado para fora.</p>
      <textarea id="colar" spellcheck="false">=== loja/pedidos.py ===
import loja.estoque
=== loja/estoque.py ===
import loja.catalogo
=== loja/catalogo.py ===
PRODUTOS = {}
</textarea>
      <button id="btn-analisar" type="button">Analisar e levantar a maquete</button>
      <p id="erro" class="alerta"></p>
    </section>
  </div>
  <footer>ARA 725 roda 100% local em 127.0.0.1:7250 — o código colado nunca sai da máquina.</footer>
</div>
<script>
"use strict";
const svg = document.getElementById("cidade");
const NS = "http://www.w3.org/2000/svg";
let grafo = null, selecionado = null, soCiclo = false;
const CORES = ["#c96f4a","#d9a441","#7d9b76","#5b84ae","#a2678a","#b5533c","#4f772d","#bc6c25"];

function el(nome, attrs, texto) {
  const e = document.createElementNS(NS, nome);
  for (const k in attrs) e.setAttribute(k, attrs[k]);
  if (texto) e.textContent = texto;
  return e;
}

function posicoes(g) {
  const porCamada = {};
  g.modulos.forEach(m => { (porCamada[m.camada] = porCamada[m.camada] || []).push(m); });
  const camadas = Object.keys(porCamada).map(Number).sort((a,b)=>b-a); // alta à esquerda
  const passo = camadas.length > 1 ? 940 / (camadas.length - 1) : 0;
  const pos = {};
  camadas.forEach((c, i) => {
    const lista = porCamada[c].slice().sort((a,b)=>a.nome.localeCompare(b.nome));
    const dx = Math.min(66, (passo - 30) / Math.max(lista.length - 1, 1) || 66);
    lista.forEach((m, j) => {
      pos[m.nome] = {
        x: 90 + i * passo + (j - (lista.length - 1) / 2) * dx,
        y: 478 - (j % 2) * 128
      };
    });
  });
  return { pos, camadas };
}

function desenhar() {
  const g = grafo;
  svg.innerHTML = "";
  // Ruas do tabuleiro: grade de quarteirões.
  for (let x = 0; x <= 1120; x += 80)
    svg.appendChild(el("line", {x1:x, y1:0, x2:x, y2:560, stroke:"#68854c", "stroke-width":10}));
  for (let y = 40; y <= 560; y += 86)
    svg.appendChild(el("line", {x1:0, y1:y, x2:1120, y2:y, stroke:"#68854c", "stroke-width":10}));
  svg.appendChild(el("rect", {x:0, y:512, width:1120, height:48, fill:"#57534b"}));
  const { pos, camadas } = posicoes(g);
  camadas.forEach((c, i) => {
    const x = 90 + i * (camadas.length > 1 ? 940 / (camadas.length - 1) : 0);
    svg.appendChild(el("text", {x:x, y:540, class:"avenida"}, "CAMADA " + c));
  });
  const altura = m => 34 + 17 * (m.fan_in + m.fan_out);
  const porNome = {}; g.modulos.forEach(m => porNome[m.nome] = m);
  const noCiclo = new Set();
  g.ciclos.forEach(c => { for (let i = 0; i + 1 < c.length; i++) noCiclo.add(c[i] + ">" + c[i+1]); });
  const vizinhos = new Set();
  if (selecionado) {
    vizinhos.add(selecionado);
    g.arestas.forEach(e => {
      if (e.de === selecionado) vizinhos.add(e.para);
      if (e.para === selecionado) vizinhos.add(e.de);
    });
  }
  // Pontes primeiro, prédios por cima.
  g.arestas.forEach(e => {
    const a = pos[e.de], b = pos[e.para];
    const ya = a.y - altura(porNome[e.de]), yb = b.y - altura(porNome[e.para]);
    const meioY = Math.min(ya, yb) - 46;
    const ciclo = noCiclo.has(e.de + ">" + e.para);
    let classe = "ponte" + (ciclo ? " ciclo" : "");
    if (selecionado && (e.de === selecionado || e.para === selecionado)) classe += " acesa";
    else if (selecionado || (soCiclo && !ciclo)) classe += " apagado";
    svg.appendChild(el("path", {class: classe,
      d: `M${a.x},${ya} C${a.x},${meioY} ${b.x},${meioY} ${b.x},${yb}`}));
    svg.appendChild(el("circle", {cx:b.x, cy:yb, r:3.4,
      fill: ciclo ? "#b3392e" : "#5d4a2a",
      class: (selecionado && !vizinhos.has(e.para)) ? "apagado" : ""}));
  });
  g.modulos.forEach((m, i) => {
    const p = pos[m.nome], h = altura(m), w = 58, prof = 20;
    const cor = CORES[i % CORES.length];
    const grupo = el("g", {class:"predio" + ((selecionado && !vizinhos.has(m.nome)) ||
        (soCiclo && !m.em_ciclo) ? " apagado" : ""),
      tabindex:"0", role:"button", "aria-label":"módulo " + m.nome});
    grupo.appendChild(el("polygon", {class:"frente",
      points:`${p.x-w/2},${p.y} ${p.x+w/2},${p.y} ${p.x+w/2},${p.y-h} ${p.x-w/2},${p.y-h}`,
      fill:cor, stroke:"#3d2c17", "stroke-width":1.6}));
    grupo.appendChild(el("polygon", {
      points:`${p.x+w/2},${p.y} ${p.x+w/2+prof},${p.y-prof} ${p.x+w/2+prof},${p.y-h-prof} ${p.x+w/2},${p.y-h}`,
      fill:cor, opacity:.62, stroke:"#3d2c17", "stroke-width":1.4}));
    grupo.appendChild(el("polygon", {
      points:`${p.x-w/2},${p.y-h} ${p.x+w/2},${p.y-h} ${p.x+w/2+prof},${p.y-h-prof} ${p.x-w/2+prof},${p.y-h-prof}`,
      fill:"#e9e2c8", stroke:"#3d2c17", "stroke-width":1.4}));
    // Janelinhas acesas conforme as conexões.
    for (let j = 0; j < m.fan_in + m.fan_out; j++) {
      const jx = p.x - w/2 + 9 + (j % 3) * 17, jy = p.y - 14 - Math.floor(j / 3) * 17;
      if (jy > p.y - h + 6)
        grupo.appendChild(el("rect", {x:jx, y:jy, width:9, height:11, fill:"#ffe9a8",
          stroke:"#3d2c17", "stroke-width":.8}));
    }
    if (m.em_ciclo)
      grupo.appendChild(el("text", {x:p.x + w/2 + prof - 2, y:p.y - h - prof - 4,
        class:"rotulo", fill:"#b3392e"}, "⚠"));
    grupo.appendChild(el("title", {}, m.nome));
    grupo.appendChild(el("text", {x:p.x + prof/2, y:p.y + 18, class:"rotulo"}, m.nome.split(".").pop()));
    const abrir = () => selecionar(m.nome);
    grupo.addEventListener("click", abrir);
    grupo.addEventListener("keydown", ev => { if (ev.key === "Enter" || ev.key === " ") abrir(); });
    svg.appendChild(grupo);
  });
  const r = g.resumo;
  document.getElementById("resumo").innerHTML =
    `<b>${r.modulos}</b> prédios-módulos · <b>${r.arestas}</b> pontes-imports · ` +
    `<b>${r.camadas}</b> avenidas-camadas · <b>${r.ciclos}</b> ciclo(s) · ` +
    `centrais: <b>${r.centrais.join(", ") || "—"}</b> · ` +
    `órfãos: <b>${r.orfaos.join(", ") || "—"}</b>`;
}

function selecionar(nome) {
  selecionado = (selecionado === nome) ? null : nome;
  soCiclo = false;
  desenhar();
  const caixa = document.getElementById("detalhe");
  if (!selecionado) return;
  const m = grafo.modulos.find(x => x.nome === nome);
  const lista = xs => xs.length ? xs.map(x => `<code>${x}</code>`).join(", ") : "ninguém";
  caixa.innerHTML = `<h2>Placa · ${m.nome}</h2>
    <p><code>${m.caminho}</code> · ${m.linguagem} · ${m.linhas} linhas<br>
    avenida-camada <b>${m.camada}</b> · fan-in <b>${m.fan_in}</b> · fan-out <b>${m.fan_out}</b>
    ${m.em_ciclo ? '· <span class="alerta">está no ciclo de import</span>' : ""}
    ${m.orfao ? "· módulo órfão, sem ponte nenhuma" : ""}</p>
    <ul><li>depende de: ${lista(m.depende_de)}</li>
        <li>usado por: ${lista(m.usado_por)}</li></ul>
    <button type="button" onclick="selecionar('${m.nome}')">Apagar o destaque</button>`;
}

async function carregarDemo() {
  const r = await fetch("/api/demo");
  grafo = await r.json();
  selecionado = null; soCiclo = false;
  desenhar();
}
document.getElementById("btn-demo").addEventListener("click", carregarDemo);
document.getElementById("btn-ciclo").addEventListener("click", () => {
  soCiclo = !soCiclo; selecionado = null; desenhar();
});
document.getElementById("btn-analisar").addEventListener("click", async () => {
  const texto = document.getElementById("colar").value;
  const arquivos = [];
  let atual = null;
  texto.split("\n").forEach(linha => {
    const m = linha.match(/^===\s*(.+?)\s*===$/);
    if (m) { atual = { caminho: m[1], conteudo: "" }; arquivos.push(atual); }
    else if (atual) atual.conteudo += linha + "\n";
  });
  const erro = document.getElementById("erro");
  if (!arquivos.length) { erro.textContent = "Separe os arquivos com linhas === caminho.py ==="; return; }
  const r = await fetch("/api/grafo", { method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ arquivos }) });
  const dados = await r.json();
  if (!r.ok) { erro.textContent = dados.erro || "não consegui analisar"; return; }
  erro.textContent = "";
  grafo = dados; selecionado = null; soCiclo = false;
  desenhar();
});
carregarDemo();
</script>
</body>
</html>
"""
