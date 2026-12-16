import { HttpClient, HttpContext } from '@angular/common/http';
import { Service, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { ERRO_TRATADO_NA_TELA } from '../../core/erros/contexto';
import { PropostaCriada, ResultadoSimulacao, SimulacaoEntrada } from './modelos';

@Service()
export class SimulacaoApi {
    private readonly http = inject(HttpClient);

    simular(entrada: SimulacaoEntrada): Observable<ResultadoSimulacao> {
        return this.http.post<ResultadoSimulacao>('/api/v1/simulacoes', entrada, {
            context: new HttpContext().set(ERRO_TRATADO_NA_TELA, true),
        });
    }

    criarProposta(entrada: SimulacaoEntrada): Observable<PropostaCriada> {
        return this.http.post<PropostaCriada>('/api/v1/propostas', entrada);
    }
}
