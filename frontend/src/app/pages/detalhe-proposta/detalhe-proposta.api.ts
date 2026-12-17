import { HttpClient, HttpContext } from '@angular/common/http';
import { Service, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { ERRO_TRATADO_NA_TELA } from '../../core/erros/contexto';
import { Acao, ItemHistorico, PropostaDetalhe, ReservaResposta } from './modelos';

const BASE = '/api/v1/propostas';

function telaTrata(): HttpContext {
  return new HttpContext().set(ERRO_TRATADO_NA_TELA, true);
}

function ifMatch(versao: number): Record<string, string> {
  return { 'If-Match': `"${versao}"` };
}

@Service()
export class DetalhePropostaApi {
    private readonly http = inject(HttpClient);

    detalhar(id: string): Observable<PropostaDetalhe> {
        return this.http.get<PropostaDetalhe>(`${BASE}/${id}`, { context: telaTrata() });
    }

    historico(id: string): Observable<ItemHistorico[]> {
        return this.http.get<ItemHistorico[]>(`${BASE}/${id}/historico`);
    }

    executar(id: string, acao: Acao, versao: number, corpo: object | null = null): Observable<unknown> {
        return this.http.post(`${BASE}/${id}/${acao}`, corpo, {
            headers: ifMatch(versao),
            context: telaTrata(),
        });
    }

    contratar(id: string, versao: number): Observable<{ id: string }> {
        return this.http.post<{ id: string }>(`${BASE}/${id}/contratar`, null, {
            headers: { ...ifMatch(versao), 'Idempotency-Key': crypto.randomUUID() },
            context: telaTrata(),
        });
    }

    reservar(id: string): Observable<ReservaResposta> {
        return this.http.post<ReservaResposta>(`${BASE}/${id}/reserva`, null, { context: telaTrata() });
    }

    liberar(id: string): Observable<unknown> {
        return this.http.delete(`${BASE}/${id}/reserva`, { context: telaTrata() });
    }
}
