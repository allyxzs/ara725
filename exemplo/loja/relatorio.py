"""Relatório do dia: lê pedidos e estoque (raiz da arquitetura)."""
import loja.estoque
import loja.pedidos


def resumo():
    return {
        "pedidos": len(loja.pedidos.PEDIDOS),
        "valor_estoque": loja.estoque.valor_em_estoque(),
    }
