import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { ResultadoSimulacao } from './modelos';
import { Simulador } from './simulador';

const CPF_VALIDO = '52998224725';

function resultadoCom(parcela: string): ResultadoSimulacao {
  return {
    score: 800,
    faixa: 'A',
    taxa_mensal: '0.0150',
    valor_liquido: '9900.00',
    comprometimento: '0.2000',
    alcada: 'SIMPLES',
    motivo_reprovacao: null,
    data_liberacao: '2027-03-02',
    iof: { total: '100.00' },
    parcelas: [
      { numero: 1, vencimento: '2027-04-02', valor: parcela, juros: '0.00', amortizacao: '0.00', saldo: '0.00' },
    ],
  };
}

describe('Simulador – respostas fora de ordem', () => {
  let httpMock: HttpTestingController;

  beforeEach(() => {
    vi.useFakeTimers();
    TestBed.configureTestingModule({
      imports: [Simulador],
      providers: [provideHttpClient(), provideHttpClientTesting(), provideRouter([])],
    });
    httpMock = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    httpMock.verify();
    vi.useRealTimers();
  });

  it('cancela a simulação anterior e mostra só o resultado da entrada mais recente', () => {
    const componente = TestBed.createComponent(Simulador).componentInstance;
    const form = componente['form'];

    form.setValue({ cpf: CPF_VALIDO, valor: '10000.00', prazo: 12, data: '' });
    vi.advanceTimersByTime(300);
    const primeira = httpMock.expectOne('/api/v1/simulacoes');
    expect(primeira.request.body.valor_solicitado).toBe('10000.00');

    form.controls.valor.setValue('20000.00');
    vi.advanceTimersByTime(300);
    const segunda = httpMock.expectOne('/api/v1/simulacoes');
    expect(segunda.request.body.valor_solicitado).toBe('20000.00');

    expect(primeira.cancelled).toBe(true);

    segunda.flush(resultadoCom('1833.60'));
    expect(componente['resultado']()?.parcelas[0].valor).toBe('1833.60');
  });

  it('não dispara uma simulação por tecla (debounce)', () => {
    const componente = TestBed.createComponent(Simulador).componentInstance;
    const form = componente['form'];

    form.setValue({ cpf: CPF_VALIDO, valor: '1000.00', prazo: 12, data: '' });
    vi.advanceTimersByTime(100);
    form.controls.valor.setValue('10000.00');
    vi.advanceTimersByTime(100);
    form.controls.valor.setValue('100000.00');
    vi.advanceTimersByTime(300);

    const requisicoes = httpMock.match('/api/v1/simulacoes');
    expect(requisicoes.length).toBe(1);
    expect(requisicoes[0].request.body.valor_solicitado).toBe('100000.00');
    requisicoes[0].flush(resultadoCom('9000.00'));
  });
});
