import { DIALOG_DATA, DialogRef } from '@angular/cdk/dialog';
import { Component, inject, signal } from '@angular/core';
import { AbstractControl, FormControl, FormGroup, ReactiveFormsModule, ValidationErrors, ValidatorFn, Validators } from '@angular/forms';
import { Observable, finalize } from 'rxjs';
import { codigoDoErro, mensagemDoErro } from '../../../core/erros/erro-api';
import { INFO_STATUS } from '../../../shared/util/status';
import { avisoDeReserva } from '../aviso-reserva';
import { PropostaDetalhe } from '../modelos';

export interface DadosMotivo {
  titulo: string;
  rotulo: string;
  textoConfirmar: string;
  obrigatorio: boolean;
  tamanhoMinimo?: number;
  executar: (texto: string) => Observable<unknown>;
  recarregar: () => Observable<PropostaDetalhe>;
}

const TAMANHO_MAXIMO = 500;

function minimoSemEspacos(minimo: number): ValidatorFn {
  return (controle: AbstractControl<string>): ValidationErrors | null => {
    const tamanho = controle.value.trim().length;
    return tamanho > 0 && tamanho < minimo ? { minimo: { minimo, atual: tamanho } } : null;
  };
}

@Component({
  imports: [ReactiveFormsModule],
  selector: 'app-motivo-dialogo',
  templateUrl: './motivo-dialogo.html',
})
export class MotivoDialogo {
  protected readonly dados = inject<DadosMotivo>(DIALOG_DATA);
  private readonly ref = inject<DialogRef<boolean>>(DialogRef);

  protected readonly tamanhoMaximo = TAMANHO_MAXIMO;
  protected readonly tamanhoMinimo = this.dados.tamanhoMinimo ?? 0;
  protected readonly form = new FormGroup({
    texto: new FormControl('', {
      nonNullable: true,
      validators: [
        Validators.maxLength(TAMANHO_MAXIMO),
        ...(this.dados.obrigatorio ? [Validators.required, Validators.pattern(/\S/)] : []),
        ...(this.tamanhoMinimo > 0 ? [minimoSemEspacos(this.tamanhoMinimo)] : []),
      ],
    }),
  });

  protected readonly texto = this.form.controls.texto;
  protected readonly enviando = signal(false);
  protected readonly erro = signal<string | null>(null);
  protected readonly conflito = signal<string | null>(null);

  protected confirmar(): void {
    if (this.texto.invalid) {
      this.texto.markAsTouched();
      return;
    }
    this.enviando.set(true);
    this.erro.set(null);
    this.conflito.set(null);

    this.dados
      .executar(this.texto.value.trim())
      .pipe(finalize(() => this.enviando.set(false)))
      .subscribe({
        next: () => this.ref.close(true),
        error: (erro: unknown) => this.tratarErro(erro),
      });
  }

  protected fechar(): void {
    this.ref.close(false);
  }

  private tratarErro(erro: unknown): void {
    const codigo = codigoDoErro(erro);
    if (codigo === 'PROPOSTA_RESERVADA') {
      this.erro.set(avisoDeReserva(erro));
      return;
    }
    if (codigo !== 'CONFLITO_VERSAO') {
      this.erro.set(mensagemDoErro(erro));
      return;
    }
    this.dados.recarregar().subscribe((d) =>
      this.conflito.set(
        `Outra pessoa alterou a proposta enquanto você escrevia. Ela agora está "${INFO_STATUS[d.status].rotulo}". ` +
          'Seu texto foi mantido: confira e confirme de novo, se ainda fizer sentido.',
      ),
    );
  }
}
