"""Catálogo de produtos: folha da arquitetura, não importa ninguém da loja."""
import json

PRODUTOS = {"cafe": 1890, "fuba": 640, "queijo": 3250}


def preco(nome):
    return PRODUTOS[nome]


def como_json():
    return json.dumps(PRODUTOS, sort_keys=True)
