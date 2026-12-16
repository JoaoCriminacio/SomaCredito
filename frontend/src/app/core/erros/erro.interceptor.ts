import { HttpErrorResponse, HttpInterceptorFn, HttpRequest } from '@angular/common/http';
import { inject } from '@angular/core';
import { catchError, throwError } from 'rxjs';
import { AvisosService } from '../avisos/avisos.service';
import { ERRO_TRATADO_NA_TELA } from './contexto';
import { mensagemDoErro } from './erro-api';

function deveAvisar(req: HttpRequest<unknown>, erro: HttpErrorResponse): boolean {
  if (req.context.get(ERRO_TRATADO_NA_TELA)) return false;
  if (erro.status === 401) return false;
  return true;
}

export const erroInterceptor: HttpInterceptorFn = (req, next) => {
  const avisos = inject(AvisosService);

  return next(req).pipe(
    catchError((erro: unknown) => {
      if (erro instanceof HttpErrorResponse && deveAvisar(req, erro)) avisos.erro(mensagemDoErro(erro));
      return throwError(() => erro);
    }),
  );
}
