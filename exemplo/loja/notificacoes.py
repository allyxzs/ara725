"""Notificações: avisa o cliente — e fecha o ciclo importando pedidos."""
import loja.pedidos


def avisar(pedido_id):
    pedido = loja.pedidos.buscar(pedido_id)
    return f"pedido {pedido_id}: {pedido['estado']}"
