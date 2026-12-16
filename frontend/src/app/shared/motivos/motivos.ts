const MOTIVOS: Readonly<Record<string, string>> = {
  SCORE_INSUFICIENTE: 'Score abaixo do mínimo para conceder crédito.',
  COMPROMETIMENTO_RENDA: 'A parcela comprometeria mais de 35% da renda do associado.',
  PENDENCIAS_EXCEDIDAS: 'Reprovada automaticamente por exceder 3 pendências.',
};

export function motivoLegivel(motivo: string): string {
  return MOTIVOS[motivo] ?? motivo;
}
