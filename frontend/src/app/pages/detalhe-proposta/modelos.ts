import { ParcelaCronograma } from '../../shared/cronograma-tabela/cronograma-tabela';
import { Status } from '../../shared/util/status';

export interface PropostaDetalhe {
  id: string;
  status: Status;
  versao: number;
  codigo_agencia: string;
  cpf: string;
  associado_nome: string;
  valor_solicitado: string;
  prazo_meses: number;
  data_liberacao: string | null;
  score: number | null;
  faixa: string | null;
  taxa_mensal: string | null;
  valor_parcela: string | null;
  iof_total: string | null;
  valor_liquido: string | null;
  comprometimento: string | null;
  alcada: string | null;
  motivo_reprovacao: string | null;
  quantidade_pendencias: number;
  submetida_em: string | null;
  expira_em: string | null;
  criado_em: string;
  parcelas: ParcelaCronograma[];
  aprovacoes: { etapa: number; usuario: string; em: string }[];
  pendencias: { descricao: string; usuario: string; em: string }[];
  reserva: { titular: string; ate: string } | null;
  contrato_id: string | null;
  criado_por_mim: boolean;
  reservada_por_mim: boolean;
  agora_servidor: string;
}

export interface ItemHistorico {
  acao: string;
  usuario: string | null;
  em: string;
}

export interface ReservaResposta {
  proposta_id: string;
  titular: string;
  reservada_ate: string;
  agora_servidor: string;
}

export type Acao =
  | 'submeter'
  | 'reenviar'
  | 'contratar'
  | 'reservar'
  | 'liberar'
  | 'aprovar'
  | 'reprovar'
  | 'pendenciar'
  | 'cancelar';

export const ROTULO_ACAO: Readonly<Record<Acao, string>> = {
  submeter: 'Submeter para análise',
  reenviar: 'Reenviar para análise',
  contratar: 'Contratar',
  reservar: 'Assumir análise',
  liberar: 'Liberar análise',
  aprovar: 'Aprovar',
  reprovar: 'Reprovar',
  pendenciar: 'Pedir documentação',
  cancelar: 'Cancelar proposta',
};

export const SUCESSO_ACAO: Readonly<Record<Acao, string>> = {
  submeter: 'Proposta submetida.',
  reenviar: 'Proposta reenviada para análise.',
  contratar: 'Contrato gerado.',
  reservar: 'Análise assumida por 10 minutos.',
  liberar: 'Análise liberada.',
  aprovar: 'Proposta aprovada.',
  reprovar: 'Proposta reprovada.',
  pendenciar: 'Pendência registrada.',
  cancelar: 'Proposta cancelada.',
};

const BASE_BOTAO =
  'rounded-md px-4 py-2 text-sm font-semibold focus-visible:outline-2 focus-visible:outline-offset-2 disabled:opacity-50';

export const ESTILO_ACAO: Readonly<Record<Acao, string>> = {
  submeter: `${BASE_BOTAO} bg-emerald-700 text-white hover:bg-emerald-800 focus-visible:outline-emerald-700`,
  reenviar: `${BASE_BOTAO} bg-emerald-700 text-white hover:bg-emerald-800 focus-visible:outline-emerald-700`,
  contratar: `${BASE_BOTAO} bg-emerald-700 text-white hover:bg-emerald-800 focus-visible:outline-emerald-700`,
  reservar: `${BASE_BOTAO} bg-sky-700 text-white hover:bg-sky-800 focus-visible:outline-sky-700`,
  aprovar: `${BASE_BOTAO} bg-emerald-700 text-white hover:bg-emerald-800 focus-visible:outline-emerald-700`,
  pendenciar: `${BASE_BOTAO} border border-amber-400 text-amber-900 hover:bg-amber-50 focus-visible:outline-amber-600`,
  liberar: `${BASE_BOTAO} border border-slate-300 text-slate-700 hover:bg-slate-100 focus-visible:outline-slate-600`,
  reprovar: `${BASE_BOTAO} border border-red-400 text-red-800 hover:bg-red-50 focus-visible:outline-red-600`,
  cancelar: `${BASE_BOTAO} border border-red-400 text-red-800 hover:bg-red-50 focus-visible:outline-red-600`,
};
