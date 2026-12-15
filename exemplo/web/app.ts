// Vitrine web: junta a API e os componentes.
import { precoFormatado } from "./api";
import { moeda } from "./ui";

export async function vitrine(): Promise<string> {
  return `café por R$ ${await precoFormatado("cafe")} (à vista ${moeda(1700)})`;
}
