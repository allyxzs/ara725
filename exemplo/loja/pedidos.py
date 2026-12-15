"""Pedidos: reserva no estoque e cobra nos pagamentos."""
import loja.estoque
import loja.pagamentos

PEDIDOS = {1: {"estado": "aberto", "itens": {"cafe": 2}}}


def buscar(pedido_id):
    return PEDIDOS[pedido_id]


def fechar(pedido_id):
    pedido = buscar(pedido_id)
    assert loja.estoque.UNIDADES["cafe"] >= pedido["itens"]["cafe"]
    pedido["total"] = loja.pagamentos.cobrar(pedido_id, pedido["itens"])
    pedido["estado"] = "fechado"
    return pedido
