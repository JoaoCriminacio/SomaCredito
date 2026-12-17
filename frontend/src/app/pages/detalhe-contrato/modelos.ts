import { ParcelaCronograma } from '../../shared/cronograma-tabela/cronograma-tabela';

export interface ParcelaContrato extends ParcelaCronograma {
  paga_em: string | null;
}

export interface Contrato {
  id: string;
  proposta_id: string;
  status: string;
  valor: string;
  taxa_mensal: string;
  valor_parcela: string;
  iof_total: string;
  data_liberacao: string;
  criado_em: string;
  liquidado_em: string | null;
  valor_liquidacao: string | null;
  parcelas_pagas: number;
  parcelas: ParcelaContrato[];
  data_referencia: string;
}

export interface SimulacaoLiquidacao {
  data: string;
  dia_util: boolean;
  parcelas_pagas: number;
  saldo_devedor: string;
  dias: number;
  juros: string;
  total: string;
}

export const STATUS_ATIVO = 'ATIVO';

export const ROTULO_STATUS_CONTRATO: Readonly<Record<string, string>> = {
  ATIVO: 'Ativo',
  LIQUIDADO: 'Liquidado',
  QUITADO: 'Quitado',
};
