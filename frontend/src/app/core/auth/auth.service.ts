import { HttpClient, HttpContext } from '@angular/common/http';
import { Service, computed, inject, signal } from '@angular/core';
import { Router } from '@angular/router';
import { Observable, catchError, finalize, map, of, shareReplay, tap, throwError } from 'rxjs';
import { ERRO_TRATADO_NA_TELA } from '../erros/contexto';
import { Tokens, Usuario } from './modelos';

const CHAVE_REFRESH = 'soma.refresh';
const API_AUTH = '/api/v1/auth';

function lerRefresh(): string | null {
  return sessionStorage.getItem(CHAVE_REFRESH);
}

@Service()
export class AuthService {
    private readonly http = inject(HttpClient);
    private readonly router = inject(Router);

    private accessToken: string | null = null;
    private renovacao$: Observable<string> | null = null;
    private readonly _usuario = signal<Usuario | null>(null);

    readonly usuario = this._usuario.asReadonly();
    readonly logado = computed(() => this._usuario() !== null);

    token(): string | null {
        return this.accessToken;
    }

    entrar(login: string, senha: string): Observable<Usuario> {
        return this.http
            .post<Tokens>(`${API_AUTH}/login`, { login, senha }, { context: telaTrata() })
            .pipe(
                tap((tokens) => this.guardar(tokens)),
                map((tokens) => tokens.usuario),
            );
    }

    renovar(): Observable<string> {
        const refresh = lerRefresh();
        if (!refresh) return throwError(() => new Error('Sem refresh token'));

        this.renovacao$ ??= this.http
            .post<Tokens>(`${API_AUTH}/refresh`, { refresh_token: refresh }, { context: telaTrata() })
            .pipe(
                tap((tokens) => this.guardar(tokens)),
                map((tokens) => tokens.access_token),
                finalize(() => (this.renovacao$ = null)),
                shareReplay(1),
            );

        return this.renovacao$;
    }

    restaurar(): Observable<boolean> {
        if (this.logado()) return of(true);
        if (!lerRefresh()) return of(false);
        return this.renovar().pipe(
            map(() => true),
            catchError(() => {
                this.limpar();
                return of(false);
            }),
        );
    }

    sair(): void {
        if (this.accessToken) {
            this.http
                .post(`${API_AUTH}/logout`, null, { context: telaTrata() })
                .subscribe({ error: () => undefined });
        }
        this.limpar();
        void this.router.navigate(['/login']);
    }

    encerrarSessaoExpirada(): void {
        const retorno = this.router.url;
        this.limpar();
        void this.router.navigate(['/login'], { queryParams: { retorno, motivo: 'expirada' } });
    }

    private guardar(tokens: Tokens): void {
        this.accessToken = tokens.access_token;
        sessionStorage.setItem(CHAVE_REFRESH, tokens.refresh_token);
        this._usuario.set(tokens.usuario);
    }

    private limpar(): void {
        this.accessToken = null;
        sessionStorage.removeItem(CHAVE_REFRESH);
        this._usuario.set(null);
    }
}

function telaTrata(): HttpContext {
  return new HttpContext().set(ERRO_TRATADO_NA_TELA, true);
}
