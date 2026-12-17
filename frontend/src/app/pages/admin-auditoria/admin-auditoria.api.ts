import { HttpClient, HttpContext, HttpParams } from '@angular/common/http';
import { Service, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { ERRO_TRATADO_NA_TELA } from '../../core/erros/contexto';

export interface ItemAuditoria {
  id: number;
  em: string;
  usuario: string | null;
  login: string | null;
  acao: string;
  entidade: string;
  entidade_id: string | null;
  antes: Record<string, unknown> | null;
  depois: Record<string, unknown> | null;
  ip: string | null;
  request_id: string | null;
}

export interface PaginaAuditoria {
  itens: ItemAuditoria[];
  proximo_cursor: string | null;
}

@Service()
export class AdminAuditoriaApi {
    private readonly http = inject(HttpClient);

  listar(params: HttpParams): Observable<PaginaAuditoria> {
    return this.http.get<PaginaAuditoria>('/api/v1/admin/auditoria', {
      params,
      context: new HttpContext().set(ERRO_TRATADO_NA_TELA, true),
    });
  }
}
