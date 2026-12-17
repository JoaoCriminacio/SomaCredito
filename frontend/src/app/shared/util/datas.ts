const FUSO = 'America/Sao_Paulo';

const FORMATO_DATA_HORA = new Intl.DateTimeFormat('pt-BR', {
  timeZone: FUSO,
  dateStyle: 'short',
  timeStyle: 'short',
});

const FORMATO_HORA = new Intl.DateTimeFormat('pt-BR', {
  timeZone: FUSO,
  hour: '2-digit',
  minute: '2-digit',
});

export function formatarData(data: string | null | undefined): string {
  if (!data) {
    return '—';
  }
  const [ano, mes, dia] = data.slice(0, 10).split('-');
  return `${dia}/${mes}/${ano}`;
}

export function formatarDataHora(instante: string | null | undefined): string {
  return instante ? FORMATO_DATA_HORA.format(new Date(instante)) : '—';
}

export function formatarHora(instante: string | null | undefined): string {
  return instante ? FORMATO_HORA.format(new Date(instante)) : '—';
}
