import type { PontoDoGrafico } from "@/types/estatisticas";

type Props = {
  titulo: string;
  coluna: string;
  pontos: PontoDoGrafico[];
};

export function TabelaDoGrafico({ titulo, coluna, pontos }: Props) {
  return (
    <table className="sr-only">
      <caption>{titulo}</caption>
      <thead>
        <tr>
          <th scope="col">{coluna}</th>
          <th scope="col">Vagas</th>
        </tr>
      </thead>
      <tbody>
        {pontos.map(({ rotulo, total }) => (
          <tr key={rotulo}>
            <th scope="row">{rotulo}</th>
            <td>{total}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
