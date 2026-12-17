import { HttpErrorResponse } from '@angular/common/http';
import { signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { EMPTY, of, throwError } from 'rxjs';
import { describe, expect, it } from 'vitest';
import { AuthService } from '../../core/auth/auth.service';
import { EventosService } from '../../core/eventos/eventos.service';
import { DetalheProposta } from './detalhe-proposta';
import { DetalhePropostaApi } from './detalhe-proposta.api';
import { PropostaDetalhe } from './modelos';

const PROPOSTA: PropostaDetalhe = {
  id: 'p1',
  status: 'EM_ANALISE',
  versao: 2,
  codigo_agencia: '073701',
  cpf: '***.982.247-**',
  associado_nome: 'Ana',
  valor_solicitado: '10000.00',
  prazo_meses: 12,
  data_liberacao: '2027-03-01',
  score: null,
  faixa: null,
  taxa_mensal: null,
  valor_parcela: null,
  iof_total: null,
  valor_liquido: null,
  comprometimento: null,
  alcada: null,
  motivo_reprovacao: null,
  quantidade_pendencias: 0,
  submetida_em: null,
  expira_em: null,
  criado_em: '2027-03-01T13:00:00+00:00',
  parcelas: [],
  aprovacoes: [],
  pendencias: [],
  reserva: null,
  contrato_id: null,
  criado_por_mim: false,
  reservada_por_mim: false,
  agora_servidor: '2027-03-01T13:00:00+00:00',
};

function erroReservada(titular: string | null, ate: string | null): HttpErrorResponse {
  return new HttpErrorResponse({
    status: 423,
    error: {
      codigo: 'PROPOSTA_RESERVADA',
      mensagem: 'Esta ação exige que você tenha a reserva da proposta.',
      detalhes: [{ campo: 'reserva', valor: { titular, ate } }],
      request_id: 'abc',
    },
  });
}

async function avisoAoReservar(erro: HttpErrorResponse): Promise<string> {
  TestBed.configureTestingModule({
    imports: [DetalheProposta],
    providers: [
      provideRouter([]),
      { provide: AuthService, useValue: { usuario: signal({ perfil: 'ANALISTA' }) } },
      { provide: EventosService, useValue: { eventos$: EMPTY } },
      {
        provide: DetalhePropostaApi,
        useValue: {
          detalhar: () => of(PROPOSTA),
          historico: () => of([]),
          reservar: () => throwError(() => erro),
        },
      },
    ],
  });
  const fixture = TestBed.createComponent(DetalheProposta);
  fixture.componentRef.setInput('id', 'p1');
  await fixture.whenStable();
  const tela: HTMLElement = fixture.nativeElement;
  const botao = Array.from(tela.querySelectorAll('button')).find((b) => b.textContent?.includes('Assumir análise'));
  botao!.click();
  await fixture.whenStable();
  return tela.querySelector('[aria-live="polite"]')?.textContent?.trim() ?? '';
}

describe('DetalheProposta – proposta reservada (423)', () => {
  it('mostra quem reservou e até que horas, no fuso de São Paulo', async () => {
    const aviso = await avisoAoReservar(erroReservada('Analista Um', '2027-03-01T13:15:00+00:00'));
    expect(aviso).toBe('Analista Um está analisando esta proposta até 10:15.');
  });

  it('não fala em outra pessoa quando não há reserva ativa', async () => {
    const aviso = await avisoAoReservar(erroReservada(null, null));
    expect(aviso).toBe('Você não está com a análise desta proposta. Assuma a análise para continuar.');
  });
});
