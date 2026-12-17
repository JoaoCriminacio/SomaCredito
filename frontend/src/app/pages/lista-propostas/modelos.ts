import { Status } from '../../shared/util/status';

export interface ReservaItem {
  titular: string;
  ate: string;
}

export interface ItemPropostas {
  id: string;
  status: Status;
  versao: number;
  cpf: string;
  associado_nome: string;
  valor_solicitado: string;
  prazo_meses: number;
  faixa: string | null;
  criado_em: string;
  reserva: ReservaItem | null;
}

export interface PaginaPropostas {
  itens: ItemPropostas[];
  proximo_cursor: string | null;
}

export const FAIXAS = ['A', 'B', 'C'] as const;
export const SEM_FAIXA = 'SEM_FAIXA';

export const ORDENACOES = [
  { valor: '-criado_em', rotulo: 'Mais recentes' },
  { valor: 'criado_em', rotulo: 'Mais antigas' },
  { valor: '-valor', rotulo: 'Maior valor' },
  { valor: 'valor', rotulo: 'Menor valor' },
] as const;

export const ORDENACAO_PADRAO = '-criado_em';
