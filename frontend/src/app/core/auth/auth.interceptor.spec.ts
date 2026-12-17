import { HttpClient, provideHttpClient, withInterceptors } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { Router, provideRouter } from '@angular/router';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { authInterceptor } from './auth.interceptor';

const USUARIO = { nome: 'Analista 1', perfil: 'ANALISTA', codigo_agencia: '073701' };
const naoEhAuth = (req: { url: string }) => !req.url.startsWith('/api/v1/auth/');

describe('authInterceptor – renovação de token', () => {
  let http: HttpClient;
  let httpMock: HttpTestingController;

  beforeEach(() => {
    sessionStorage.setItem('soma.refresh', 'refresh-antigo');
    TestBed.configureTestingModule({
      providers: [
        provideHttpClient(withInterceptors([authInterceptor])),
        provideHttpClientTesting(),
        provideRouter([]),
      ],
    });
    http = TestBed.inject(HttpClient);
    httpMock = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    httpMock.verify();
    sessionStorage.clear();
  });

  it('com dois 401 ao mesmo tempo, faz UM refresh e reenvia as duas com o token novo', () => {
    const respostas: unknown[] = [];
    http.get('/api/v1/propostas').subscribe((r) => respostas.push(r));
    http.get('/api/v1/associados').subscribe((r) => respostas.push(r));

    const originais = httpMock.match(naoEhAuth);
    expect(originais.length).toBe(2);
    originais.forEach((r) =>
      r.flush({ codigo: 'TOKEN_EXPIRADO' }, { status: 401, statusText: 'Unauthorized' }),
    );

    const refresh = httpMock.match('/api/v1/auth/refresh');
    expect(refresh.length).toBe(1);
    expect(refresh[0].request.body).toEqual({ refresh_token: 'refresh-antigo' });
    refresh[0].flush({ access_token: 'token-novo', refresh_token: 'refresh-novo', usuario: USUARIO });

    const reenviadas = httpMock.match(naoEhAuth);
    expect(reenviadas.length).toBe(2);
    reenviadas.forEach((r) => {
      expect(r.request.headers.get('Authorization')).toBe('Bearer token-novo');
      r.flush({ ok: true });
    });

    expect(respostas).toEqual([{ ok: true }, { ok: true }]);
    expect(sessionStorage.getItem('soma.refresh')).toBe('refresh-novo');
  });

  it('se o refresh falhar, encerra a sessão e manda para o login', () => {
    const router = TestBed.inject(Router);
    const navegar = vi.spyOn(router, 'navigate').mockResolvedValue(true);

    http.get('/api/v1/propostas').subscribe({ error: () => undefined });
    httpMock.expectOne('/api/v1/propostas').flush(null, { status: 401, statusText: 'Unauthorized' });
    httpMock.expectOne('/api/v1/auth/refresh').flush(null, { status: 401, statusText: 'Unauthorized' });

    expect(sessionStorage.getItem('soma.refresh')).toBeNull();
    expect(navegar).toHaveBeenCalledWith(['/login'], expect.objectContaining({
      queryParams: expect.objectContaining({ motivo: 'expirada' }),
    }));
  });
});
