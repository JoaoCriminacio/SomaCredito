import { HttpParams } from '@angular/common/http';
import { ParamMap } from '@angular/router';
import { Status } from '../../shared/util/status';
import { ORDENACAO_PADRAO } from './modelos';

export interface ValoresFiltro {
  status: Status[];
  faixa: string;
  valor_min: string | null;
  valor_max: string | null;
  criada_de: string;
  criada_ate: string;
  ordenacao: string;
}

export function lerFiltros(m: ParamMap): ValoresFiltro {
  return {
    status: m.getAll('status') as Status[],
    faixa: m.get('faixa') ?? '',
    valor_min: m.get('valor_min'),
    valor_max: m.get('valor_max'),
    criada_de: m.get('criada_de') ?? '',
    criada_ate: m.get('criada_ate') ?? '',
    ordenacao: m.get('ordenacao') ?? ORDENACAO_PADRAO,
  };
}

export function paraQueryParams(v: ValoresFiltro): Record<string, string | string[]> {
  const params: Record<string, string | string[]> = {};
  if (v.status.length) params['status'] = v.status;
  if (v.faixa) params['faixa'] = v.faixa;
  if (v.valor_min) params['valor_min'] = v.valor_min;
  if (v.valor_max) params['valor_max'] = v.valor_max;
  if (v.criada_de) params['criada_de'] = v.criada_de;
  if (v.criada_ate) params['criada_ate'] = v.criada_ate;
  if (v.ordenacao !== ORDENACAO_PADRAO) params['ordenacao'] = v.ordenacao;
  return params;
}

export function paraHttpParams(m: ParamMap, cpf: string): HttpParams {
  let params = new HttpParams();
  for (const chave of m.keys) {
    for (const valor of m.getAll(chave)) {
      params = params.append(chave, valor);
    }
  }
  return cpf ? params.set('cpf', cpf) : params;
}

export function mesmosParams(a: object, b: object): boolean {
  return JSON.stringify(a) === JSON.stringify(b);
}
