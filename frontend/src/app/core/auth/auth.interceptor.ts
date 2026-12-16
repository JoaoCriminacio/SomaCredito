import { HttpErrorResponse, HttpInterceptorFn, HttpRequest } from '@angular/common/http';
import { inject } from '@angular/core';
import { catchError, switchMap, throwError } from 'rxjs';
import { AuthService } from './auth.service';

function comToken(req: HttpRequest<unknown>, token: string | null): HttpRequest<unknown> {
  return token ? req.clone({ setHeaders: { Authorization: `Bearer ${token}` } }) : req;
}

export const authInterceptor: HttpInterceptorFn = (req, next) => {
  if (!req.url.startsWith('/api/')) return next(req);

  const auth = inject(AuthService);
  const tokenUsado = auth.token();
  const ehRotaDeAuth = req.url.startsWith('/api/v1/auth/');

  return next(comToken(req, tokenUsado)).pipe(
    catchError((erro: unknown) => {
      if (!(erro instanceof HttpErrorResponse) || erro.status !== 401 || ehRotaDeAuth) return throwError(() => erro);

      const atual = auth.token();
      if (atual && atual !== tokenUsado) return next(comToken(req, atual));

      return auth.renovar().pipe(
        catchError((erroRenovacao: unknown) => {
          auth.encerrarSessaoExpirada();
          return throwError(() => erroRenovacao);
        }),
        switchMap((novo) => next(comToken(req, novo))),
      );
    }),
  );
};
