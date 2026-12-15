// Cliente da API da loja; formata valores com a ui.
import { moeda } from "./ui";

export async function precoFormatado(nome: string): Promise<string> {
  const resposta = await fetch(`/preco/${nome}`);
  const dados = await resposta.json();
  return moeda(dados.centavos);
}
