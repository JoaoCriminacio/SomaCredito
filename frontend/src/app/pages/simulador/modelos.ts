export interface SimulacaoEntrada {
  cpf: string;
  valor_solicitado: string;
  prazo_meses: number;
  data_liberacao: string | null;
}

export interface ParcelaSimulada {
  numero: number;
  vencimento: string;
  valor: string;
  juros: string;
  amortizacao: string;
  saldo: string;
}

export interface ResultadoSimulacao {
  score: number;
  faixa: string | null;
  taxa_mensal: string | null;
  valor_liquido: string | null;
  comprometimento: string | null;
  alcada: string;
  motivo_reprovacao: string | null;
  data_liberacao: string;
  iof: { total: string } | null;
  parcelas: ParcelaSimulada[];
}

export interface PropostaCriada {
  id: string;
  versao: number;
}

export const VALOR_MINIMO = '1000.00';
export const VALOR_MAXIMO = '150000.00';
export const PRAZO_MINIMO = 6;
export const PRAZO_MAXIMO = 60;
