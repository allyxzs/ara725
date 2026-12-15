"""Utilidades de texto que ninguém importa ainda: módulo órfão."""


def titulo(texto):
    return " ".join(p.capitalize() for p in texto.split())
