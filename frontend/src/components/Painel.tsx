import { CartoesDoPainel } from "@/components/CartoesDoPainel";
import { EstadoErro } from "@/components/Estados";
import { GraficoVagasPorArea } from "@/components/GraficoVagasPorArea";
import { GraficoVagasPorDia } from "@/components/GraficoVagasPorDia";
import { ListaDeGrupos } from "@/components/ListaDeGrupos";
import { ErroApi } from "@/lib/api";
import {
  buscarEstatisticas,
  grupos,
  rotuloDaFonte,
  rotuloDoTipoNoPainel,
  serieDiaria,
  totalDosUltimosDias,
} from "@/lib/estatisticas";
import { formatarDataHora } from "@/lib/formatar";
import type { Estatisticas } from "@/types/estatisticas";

type Props = {
  buscar?: () => Promise<Estatisticas>;
};

export async function Painel({ buscar = buscarEstatisticas }: Props) {
  let stats: Estatisticas;
  try {
    stats = await buscar();
  } catch (erro) {
    const mensagem = erro instanceof ErroApi ? erro.message : "Erro inesperado.";
    return <EstadoErro titulo="Não deu para carregar o painel." mensagem={mensagem} />;
  }

  const ultimaColeta = formatarDataHora(stats.ultima_coleta);
  const semana = totalDosUltimosDias(stats.vagas_por_dia, 7);

  return (
    <div className="space-y-5">
      <p className="text-sm text-slate-600">
        {ultimaColeta ? `Última coleta: ${ultimaColeta}.` : "Nenhuma coleta terminou ainda."}
      </p>
      <CartoesDoPainel
        cartoes={[
          {
            rotulo: "Vagas coletadas",
            valor: stats.total_vagas,
            detalhe: `${semana.toLocaleString("pt-BR")} nos últimos 7 dias`,
          },
          { rotulo: "Alertas enviados", valor: stats.total_alertas },
          { rotulo: "Usuários", valor: stats.total_usuarios },
        ]}
      />
      {stats.total_vagas === 0 ? (
        <div className="rounded-lg border border-dashed border-slate-300 bg-white p-8 text-center">
          <p className="font-medium text-slate-800">Ainda não há vagas para mostrar.</p>
          <p className="mt-2 text-sm text-slate-600">
            Os gráficos aparecem depois da primeira coleta. Rode <code>make coletar</code> ou
            espere o worker.
          </p>
        </div>
      ) : (
        <>
          <GraficoVagasPorDia pontos={serieDiaria(stats.vagas_por_dia)} />
          <GraficoVagasPorArea pontos={grupos(stats.vagas_por_area)} />
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <ListaDeGrupos titulo="Por tipo" pontos={grupos(stats.vagas_por_tipo, rotuloDoTipoNoPainel)} />
            <ListaDeGrupos titulo="Por fonte" pontos={grupos(stats.vagas_por_fonte, rotuloDaFonte)} />
          </div>
        </>
      )}
    </div>
  );
}
