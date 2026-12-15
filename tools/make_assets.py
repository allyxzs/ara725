#!/usr/bin/env python3
"""Gera assets/print.png e assets/demo.gif (820x460) com PIL.

Desenha a mesma maquete de cidade da interface web, com os dados reais da
demo (core.demo()): prédios-módulos por camada, altura = fan-in + fan-out,
pontes = imports, vermelhas tracejadas = ciclo. O GIF anima um bondinho
atravessando a avenida e o pulso das pontes do ciclo.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from arquitetura import core  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

LARG, ALT = 820, 460
CORES = ["#c96f4a", "#d9a441", "#7d9b76", "#5b84ae",
         "#a2678a", "#b5533c", "#4f772d", "#bc6c25"]
FONTE = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
FONTE_NEGRITO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"


def fonte(tamanho, negrito=False):
    try:
        return ImageFont.truetype(FONTE_NEGRITO if negrito else FONTE, tamanho)
    except OSError:
        return ImageFont.load_default()


def posicoes(grafo):
    por_camada = {}
    for m in grafo["modulos"]:
        por_camada.setdefault(m["camada"], []).append(m)
    camadas = sorted(por_camada, reverse=True)  # camada alta à esquerda
    passo = 596 / max(len(camadas) - 1, 1)
    pos = {}
    for i, camada in enumerate(camadas):
        lista = sorted(por_camada[camada], key=lambda m: m["nome"])
        dx = min(52, (passo - 24) / max(len(lista) - 1, 1)) if len(lista) > 1 else 0
        for j, m in enumerate(lista):
            pos[m["nome"]] = (88 + i * passo + (j - (len(lista) - 1) / 2) * dx,
                              392 - (j % 2) * 104)
    return pos, camadas, passo


def altura(m):
    return 30 + 15 * (m["fan_in"] + m["fan_out"])


def desenhar(grafo, quadro=0, total_quadros=12):
    img = Image.new("RGB", (LARG, ALT), "#2e2620")
    d = ImageDraw.Draw(img)
    # Placa de latão
    d.rounded_rectangle([18, 12, 520, 62], 4, fill="#c9a44e", outline="#7d6125", width=2)
    d.text((34, 20), "ARA 725 · ARQUITETURA VISUAL", font=fonte(19, True), fill="#3a2c10")
    d.text((34, 44), "maquete da cidade-código", font=fonte(12), fill="#5c4718")
    r = grafo["resumo"]
    d.text((540, 22), f"{r['modulos']} prédios · {r['arestas']} pontes",
           font=fonte(13, True), fill="#f0c96a")
    d.text((540, 42), f"{r['camadas']} camadas · {r['ciclos']} ciclo",
           font=fonte(13), fill="#e8dcc0")
    # Tabuleiro da maquete
    d.rounded_rectangle([14, 74, LARG - 14, ALT - 14], 6,
                        fill="#7a9a5b", outline="#8a6b42", width=10)
    for x in range(70, LARG - 20, 62):
        d.line([x, 82, x, ALT - 22], fill="#68854c", width=8)
    for y in range(140, ALT - 22, 68):
        d.line([22, y, LARG - 22, y], fill="#68854c", width=8)
    d.rectangle([22, ALT - 62, LARG - 22, ALT - 22], fill="#57534b")  # avenida

    pos, camadas, passo = posicoes(grafo)
    por_nome = {m["nome"]: m for m in grafo["modulos"]}
    no_ciclo = set()
    for ciclo in grafo["ciclos"]:
        for a, b in zip(ciclo, ciclo[1:]):
            no_ciclo.add((a, b))
    # Pontes (curvas quadráticas amostradas)
    for e in grafo["arestas"]:
        ax, ay = pos[e["de"]]
        bx, by = pos[e["para"]]
        ay -= altura(por_nome[e["de"]])
        by -= altura(por_nome[e["para"]])
        cx, cy = (ax + bx) / 2, min(ay, by) - 52
        ciclo = (e["de"], e["para"]) in no_ciclo
        pontos = []
        for t_i in range(33):
            t = t_i / 32
            x = (1 - t) ** 2 * ax + 2 * (1 - t) * t * cx + t ** 2 * bx
            y = (1 - t) ** 2 * ay + 2 * (1 - t) * t * cy + t ** 2 * by
            pontos.append((x, y))
        if ciclo:
            # Tracejado que "anda" com o quadro do GIF.
            for i in range(len(pontos) - 1):
                if (i + quadro) % 4 < 2:
                    d.line([pontos[i], pontos[i + 1]], fill="#b3392e", width=3)
        else:
            d.line(pontos, fill="#5d4a2a", width=2)
        d.ellipse([bx - 3, by - 3, bx + 3, by + 3],
                  fill="#b3392e" if ciclo else "#5d4a2a")
    # Prédios
    for i, m in enumerate(grafo["modulos"]):
        x, y = pos[m["nome"]]
        h, w, prof = altura(m), 44, 15
        cor = CORES[i % len(CORES)]
        d.polygon([(x + w / 2, y), (x + w / 2 + prof, y - prof),
                   (x + w / 2 + prof, y - h - prof), (x + w / 2, y - h)],
                  fill=cor, outline="#3d2c17")
        d.polygon([(x - w / 2, y - h), (x + w / 2, y - h),
                   (x + w / 2 + prof, y - h - prof), (x - w / 2 + prof, y - h - prof)],
                  fill="#e9e2c8", outline="#3d2c17")
        d.rectangle([x - w / 2, y - h, x + w / 2, y], fill=cor, outline="#3d2c17", width=2)
        for j in range(m["fan_in"] + m["fan_out"]):
            jx = x - w / 2 + 7 + (j % 3) * 13
            jy = y - 13 - (j // 3) * 15
            if jy > y - h + 5:
                d.rectangle([jx, jy, jx + 7, jy + 9], fill="#ffe9a8", outline="#3d2c17")
        if m["em_ciclo"]:
            d.text((x + w / 2 + prof - 4, y - h - prof - 16), "!",
                   font=fonte(15, True), fill="#b3392e")
    for m in grafo["modulos"]:
        x, y = pos[m["nome"]]
        rotulo = m["nome"].rsplit(".", 1)[-1]
        largura = d.textlength(rotulo, font=fonte(10))
        d.rectangle([x + 7 - largura / 2 - 2, y + 3,
                     x + 7 + largura / 2 + 2, y + 17], fill="#e9e2c8")
        d.text((x + 7 - largura / 2, y + 4), rotulo, font=fonte(10), fill="#2c2113")
    for m in grafo["modulos"]:
        x, y = pos[m["nome"]]
        rotulo = m["nome"].rsplit(".", 1)[-1]
        largura = d.textlength(rotulo, font=fonte(10))
        d.rectangle([x + 7 - largura / 2 - 2, y + 3,
                     x + 7 + largura / 2 + 2, y + 17], fill="#e9e2c8")
        d.text((x + 7 - largura / 2, y + 4), rotulo, font=fonte(10), fill="#2c2113")
    for i, camada in enumerate(camadas):
        texto = f"CAMADA {camada}"
        d.text((88 + i * passo - d.textlength(texto, font=fonte(11)) / 2, 96),
               texto, font=fonte(11), fill="#f4ecd8")
    # Bondinho atravessando a avenida
    bx = 30 + (LARG - 110) * quadro / max(total_quadros - 1, 1)
    by = ALT - 58
    d.rounded_rectangle([bx, by, bx + 46, by + 22], 4, fill="#d9a441", outline="#3d2c17", width=2)
    for j in range(3):
        d.rectangle([bx + 5 + j * 14, by + 4, bx + 15 + j * 14, by + 13],
                    fill="#fdf6e0", outline="#3d2c17")
    d.ellipse([bx + 6, by + 20, bx + 16, by + 30], fill="#2c2113")
    d.ellipse([bx + 30, by + 20, bx + 40, by + 30], fill="#2c2113")
    return img


def main():
    grafo = core.demo()
    destino = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets")
    os.makedirs(destino, exist_ok=True)
    desenhar(grafo, quadro=1).save(os.path.join(destino, "print.png"))
    quadros = [desenhar(grafo, quadro=i) for i in range(12)]
    quadros[0].save(os.path.join(destino, "demo.gif"), save_all=True,
                    append_images=quadros[1:], duration=180, loop=0)
    print("assets/print.png e assets/demo.gif gerados (820x460, 12 quadros)")


if __name__ == "__main__":
    main()
