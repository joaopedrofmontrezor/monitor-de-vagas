export type TipoDeVaga = "estagio" | "junior" | "edital";

export type Perfil = {
  area: string | null;
  palavras_chave: string[];
  cidade: string | null;
  aceita_remoto: boolean;
  tipo: TipoDeVaga;
  ativo: boolean;
  configurado: boolean;
  atualizado_em: string | null;
};

export type DadosDoPerfil = Omit<Perfil, "configurado" | "atualizado_em">;

export type ErrosDoPerfil = {
  palavras_chave?: string;
  cidade?: string;
  tipo?: string;
  geral?: string;
};

export type EstadoDoPerfil = {
  dados: DadosDoPerfil;
  erros: ErrosDoPerfil;
  salvo: boolean;
};

export type CodigoTelegram = {
  codigo: string;
  expira_em: string;
  bot: string | null;
  link: string | null;
};

export type EstadoDoCodigo = { codigo: CodigoTelegram | null; erro?: string };
