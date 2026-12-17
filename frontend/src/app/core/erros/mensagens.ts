export type CodigoErro =
  | 'VALIDACAO_CAMPO'
  | 'CPF_INVALIDO'
  | 'ASSOCIADO_NAO_ENCONTRADO'
  | 'VALOR_FORA_LIMITE'
  | 'PRAZO_FORA_LIMITE'
  | 'DATA_INVALIDA'
  | 'TRANSICAO_INVALIDA'
  | 'PROPOSTA_EXPIRADA'
  | 'PARCELA_FORA_DE_ORDEM'
  | 'VALOR_PAGAMENTO_DIVERGENTE'
  | 'CONTRATO_ENCERRADO'
  | 'NAO_AUTENTICADO'
  | 'TOKEN_EXPIRADO'
  | 'SEM_PERMISSAO'
  | 'SEGREGACAO_FUNCOES'
  | 'ALCADA_INSUFICIENTE'
  | 'NAO_ENCONTRADO'
  | 'CONFLITO_VERSAO'
  | 'PROPOSTA_RESERVADA'
  | 'FERIADO_JA_CADASTRADO';

export const MENSAGENS_ERRO: Readonly<Partial<Record<CodigoErro, string>>> = {
  NAO_AUTENTICADO: 'Sua sessão expirou. Entre novamente.',
  TOKEN_EXPIRADO: 'Sua sessão expirou. Entre novamente.',
  SEM_PERMISSAO: 'Você não tem permissão para esta ação.',
  ALCADA_INSUFICIENTE: 'Esta proposta precisa da decisão de um gerente.',
  NAO_ENCONTRADO: 'Registro não encontrado.',
  PROPOSTA_EXPIRADA: 'Esta proposta expirou e não aceita mais ações.',
  CONFLITO_VERSAO: 'A proposta foi alterada por outra pessoa. Recarregue para ver a versão atual.',
  PROPOSTA_RESERVADA: 'Outra pessoa está analisando esta proposta.',
  SEGREGACAO_FUNCOES: 'Você não pode decidir sobre uma proposta que criou ou já aprovou.',
};
