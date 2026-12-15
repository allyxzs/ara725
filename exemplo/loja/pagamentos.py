"""Pagamentos: cobra pelo catálogo e avisa pelas notificações."""
import loja.catalogo
import loja.notificacoes


def cobrar(pedido_id, itens):
    total = sum(loja.catalogo.preco(n) * q for n, q in itens.items())
    loja.notificacoes.avisar(pedido_id)
    return total
