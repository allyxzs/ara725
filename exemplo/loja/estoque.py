"""Estoque: sabe o preço pelo catálogo e conta as unidades."""
from loja import catalogo

UNIDADES = {"cafe": 12, "fuba": 30, "queijo": 4}


def valor_em_estoque():
    return sum(catalogo.preco(n) * q for n, q in UNIDADES.items())
