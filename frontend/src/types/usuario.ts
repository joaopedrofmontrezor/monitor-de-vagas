export type Usuario = {
  id: number;
  email: string;
  telegram_vinculado: boolean;
  criado_em: string;
};

export type ErrosDoFormulario = {
  email?: string;
  senha?: string;
  confirmacao?: string;
  geral?: string;
};

export type EstadoDoFormulario = {
  erros: ErrosDoFormulario;
  email: string;
};
