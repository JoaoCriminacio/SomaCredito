import { DIALOG_DATA, DialogRef } from '@angular/cdk/dialog';
import { HttpErrorResponse } from '@angular/common/http';
import { TestBed } from '@angular/core/testing';
import { of, throwError } from 'rxjs';
import { describe, expect, it, vi } from 'vitest';
import { PropostaDetalhe } from '../modelos';
import { DadosMotivo, MotivoDialogo } from './motivo-dialogo';

const MOTIVO = 'Renda não comprovada';

function conflitoDeVersao(): HttpErrorResponse {
  return new HttpErrorResponse({
    status: 409,
    error: { codigo: 'CONFLITO_VERSAO', mensagem: 'A versão mudou.' },
  });
}

describe('MotivoDialogo – conflito de versão (409)', () => {
  it('mantém o texto digitado, explica o que mudou e permite confirmar de novo', async () => {
    const executar = vi
      .fn()
      .mockReturnValueOnce(throwError(() => conflitoDeVersao()))
      .mockReturnValueOnce(of({}));
    const recarregar = vi.fn(() => of({ status: 'AGUARDANDO_GERENTE' } as PropostaDetalhe));
    const fechar = vi.fn();

    const dados: DadosMotivo = {
      titulo: 'Reprovar proposta',
      rotulo: 'Motivo da reprovação',
      textoConfirmar: 'Reprovar',
      obrigatorio: true,
      executar,
      recarregar,
    };

    TestBed.configureTestingModule({
      imports: [MotivoDialogo],
      providers: [
        { provide: DIALOG_DATA, useValue: dados },
        { provide: DialogRef, useValue: { close: fechar } },
      ],
    });

    const fixture = TestBed.createComponent(MotivoDialogo);
    await fixture.whenStable();
    const tela: HTMLElement = fixture.nativeElement;
    const textarea = tela.querySelector('textarea')!;
    const confirmar = () => tela.querySelector<HTMLButtonElement>('button[type="submit"]')!.click();

    textarea.value = MOTIVO;
    textarea.dispatchEvent(new Event('input'));
    confirmar();
    await fixture.whenStable();

    expect(executar).toHaveBeenCalledWith(MOTIVO);
    expect(recarregar).toHaveBeenCalledTimes(1);
    expect(fechar).not.toHaveBeenCalled();
    expect(textarea.value).toBe(MOTIVO);
    expect(tela.querySelector('[role="alert"]')?.textContent).toContain('Aguardando gerente');

    confirmar();
    await fixture.whenStable();

    expect(executar).toHaveBeenCalledTimes(2);
    expect(executar).toHaveBeenLastCalledWith(MOTIVO);
    expect(fechar).toHaveBeenCalledWith(true);
  });
});
