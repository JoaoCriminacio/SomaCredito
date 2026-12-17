import { HttpClient, HttpContext } from '@angular/common/http';
import { Service, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { ERRO_TRATADO_NA_TELA } from '../../core/erros/contexto';
import { Contrato, SimulacaoLiquidacao } from './modelos';

const BASE = '/api/v1/contratos';

function telaTrata(): HttpContext {
  return new HttpContext().set(ERRO_TRATADO_NA_TELA, true);
}

@Service()
export class DetalheContratoApi {
    private readonly http = inject(HttpClient);

  obter(id: string): Observable<Contrato> {
    return this.http.get<Contrato>(`${BASE}/${id}`, { context: telaTrata() });
  }

  simularLiquidacao(id: string, data: string): Observable<SimulacaoLiquidacao> {
    return this.http.get<SimulacaoLiquidacao>(`${BASE}/${id}/liquidacao`, {
      params: { data },
      context: telaTrata(),
    });
  }

  pagar(id: string, numero: number, valor: string, chave: string): Observable<Contrato> {
    return this.http.post<Contrato>(
      `${BASE}/${id}/parcelas/${numero}/pagamentos`,
      { valor },
      { headers: { 'Idempotency-Key': chave }, context: telaTrata() },
    );
  }

  liquidar(id: string): Observable<Contrato> {
    return this.http.post<Contrato>(`${BASE}/${id}/liquidacao`, null, { context: telaTrata() });
  }
}
