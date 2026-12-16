import { HttpErrorResponse } from '@angular/common/http';
import { CodigoErro, MENSAGENS_ERRO } from './mensagens';

export interface CorpoErroApi {
  codigo?: string;
  mensagem?: string;
  detalhes?: Record<string, unknown> | null;
  request_id?: string;
}

function corpoDoErro(erro: HttpErrorResponse): CorpoErroApi {
  return erro.error !== null && typeof erro.error === 'object'
    ? (erro.error as CorpoErroApi)
    : {};
}

export function codigoDoErro(erro: unknown): string | null {
  return erro instanceof HttpErrorResponse ? (corpoDoErro(erro).codigo ?? null) : null;
}

export function detalhesDoErro(erro: unknown): Record<string, unknown> | null {
  return erro instanceof HttpErrorResponse ? (corpoDoErro(erro).detalhes ?? null) : null;
}

export function mensagemDoErro(erro: unknown): string {
  if (!(erro instanceof HttpErrorResponse)) return 'Erro inesperado.';
  if (erro.status === 0) return 'Não foi possível falar com o servidor. Verifique sua conexão.';

  const corpo = corpoDoErro(erro);
  const texto =
    (corpo.codigo ? MENSAGENS_ERRO[corpo.codigo as CodigoErro] : undefined) ??
    corpo.mensagem ??
    'Erro inesperado.';
  const protocolo = corpo.request_id ?? erro.headers.get('X-Request-Id');

  return protocolo ? `${texto} (protocolo ${protocolo})` : texto;
}
