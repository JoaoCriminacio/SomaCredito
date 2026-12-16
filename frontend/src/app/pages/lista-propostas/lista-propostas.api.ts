import { HttpClient, HttpContext, HttpParams } from '@angular/common/http';
import { Service, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { ERRO_TRATADO_NA_TELA } from '../../core/erros/contexto';
import { PaginaPropostas } from './modelos';

@Service()
export class ListaPropostasApi {
    private readonly http = inject(HttpClient);

    listar(params: HttpParams): Observable<PaginaPropostas> {
        return this.http.get<PaginaPropostas>('/api/v1/propostas', {
            params,
            context: new HttpContext().set(ERRO_TRATADO_NA_TELA, true),
        });
    }
}
