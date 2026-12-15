// Componentes visuais da vitrine: folha, não importa ninguém.
export function moeda(centavos: number): string {
  return (centavos / 100).toFixed(2).replace(".", ",");
}
