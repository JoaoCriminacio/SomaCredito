import { HttpClient, HttpContext } from '@angular/common/http';
import { Service, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { ERRO_TRATADO_NA_TELA } from '../../core/erros/contexto';

export interface Feriado {
  data: string;
  descricao: string;
}

const BASE = '/api/v1/admin/feriados';

@Service()
export class AdminFeriadosApi {
    private readonly http = inject(HttpClient);

  listar(): Observable<Feriado[]> {
    return this.http.get<Feriado[]>(BASE);
  }

  criar(feriado: Feriado): Observable<Feriado> {
    return this.http.post<Feriado>(BASE, feriado, {
      context: new HttpContext().set(ERRO_TRATADO_NA_TELA, true),
    });
  }

  remover(data: string): Observable<unknown> {
    return this.http.delete(`${BASE}/${data}`);
  }
}
