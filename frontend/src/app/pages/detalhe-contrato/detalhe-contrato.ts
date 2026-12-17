import { HttpErrorResponse } from '@angular/common/http';
import { Component, computed, inject, input, signal } from '@angular/core';
import { takeUntilDestroyed, toObservable } from '@angular/core/rxjs-interop';
import { FormControl, ReactiveFormsModule, Validators } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { EMPTY, catchError, filter, finalize, switchMap, tap } from 'rxjs';
import { AuthService } from '../../core/auth/auth.service';
import { AvisosService } from '../../core/avisos/avisos.service';
import { mensagemDoErro } from '../../core/erros/erro-api';
import { formatarData, formatarDataHora } from '../../shared/util/datas';
import { formatarReais, formatarTaxa } from '../../shared/dinheiro/dinheiro';
import { MascaraMoeda } from '../../shared/mascaras/mascara-moeda';
import { DetalheContratoApi } from './detalhe-contrato.api';
import { Contrato, ROTULO_STATUS_CONTRATO, STATUS_ATIVO, SimulacaoLiquidacao } from './modelos';


@Component({
  imports: [RouterLink, ReactiveFormsModule, MascaraMoeda],
  selector: 'app-detalhe-contrato',
  templateUrl: './detalhe-contrato.html',
})
export class DetalheContrato {
  readonly id = input.required<string>();

  private readonly api = inject(DetalheContratoApi);
  private readonly auth = inject(AuthService);
  private readonly avisos = inject(AvisosService);

  protected readonly contrato = signal<Contrato | null>(null);
  protected readonly estado = signal<'carregando' | 'pronto' | 'nao-encontrado' | 'erro'>('carregando');

  protected readonly ehOperador = computed(() => this.auth.usuario()?.perfil === 'OPERADOR');
  protected readonly ativo = computed(() => this.contrato()?.status === STATUS_ATIVO);
  protected readonly proximaParcela = computed(
    () => this.contrato()?.parcelas.find((p) => !p.paga_em) ?? null,
  );

  protected readonly valorPagamento = new FormControl<string | null>(null, Validators.required);
  protected readonly pagando = signal(false);
  protected readonly erroPagamento = signal<string | null>(null);
  private chavePagamento = crypto.randomUUID();

  protected readonly dataLiquidacao = new FormControl('', { nonNullable: true });
  protected readonly simulacao = signal<SimulacaoLiquidacao | null>(null);
  protected readonly simulando = signal(false);
  protected readonly erroLiquidacao = signal<string | null>(null);
  protected readonly confirmando = signal(false);
  protected readonly liquidando = signal(false);
  protected readonly simulacaoEhDeHoje = computed(() => {
    const c = this.contrato();
    const s = this.simulacao();
    return !!c && !!s && s.data === c.data_referencia;
  });

  protected readonly rotuloStatus = ROTULO_STATUS_CONTRATO;
  protected readonly formatarReais = formatarReais;
  protected readonly formatarTaxa = formatarTaxa;
  protected readonly formatarData = formatarData;
  protected readonly formatarDataHora = formatarDataHora;

  constructor() {
    toObservable(this.id)
      .pipe(
        switchMap((id) => {
          this.estado.set('carregando');
          return this.api.obter(id).pipe(
            catchError((erro: unknown) => {
              const naoExiste = erro instanceof HttpErrorResponse && erro.status === 404;
              this.estado.set(naoExiste ? 'nao-encontrado' : 'erro');
              return EMPTY;
            }),
          );
        }),
        takeUntilDestroyed(),
      )
      .subscribe((contrato) => {
        this.aplicarContrato(contrato);
        this.estado.set('pronto');
        if (!this.dataLiquidacao.value) this.dataLiquidacao.setValue(contrato.data_referencia);
      });

    this.dataLiquidacao.valueChanges
      .pipe(
        filter((data) => !!data && this.ativo()),
        tap(() => {
          this.erroLiquidacao.set(null);
          this.confirmando.set(false);
          this.simulando.set(true);
        }),
        switchMap((data) =>
          this.api.simularLiquidacao(this.id(), data).pipe(
            catchError((erro: unknown) => {
              this.simulacao.set(null);
              this.erroLiquidacao.set(mensagemDoErro(erro));
              return EMPTY;
            }),
            finalize(() => this.simulando.set(false)),
          ),
        ),
        takeUntilDestroyed(),
      )
      .subscribe((simulacao) => this.simulacao.set(simulacao));
  }

  protected pagar(): void {
    const c = this.contrato();
    const parcela = this.proximaParcela();
    if (!c || !parcela || this.valorPagamento.invalid) {
      this.valorPagamento.markAsTouched();
      return;
    }

    this.pagando.set(true);
    this.erroPagamento.set(null);
    this.api
      .pagar(c.id, parcela.numero, this.valorPagamento.value!, this.chavePagamento)
      .pipe(finalize(() => this.pagando.set(false)))
      .subscribe({
        next: (atualizado) => {
          this.chavePagamento = crypto.randomUUID();
          this.aplicarContrato(atualizado);
          this.avisos.sucesso(`Pagamento da parcela ${parcela.numero} registrado.`);
          this.resimular();
        },
        error: (erro: unknown) => {
          const reenviavel =
            erro instanceof HttpErrorResponse && (erro.status === 0 || erro.status >= 500);
          if (!reenviavel) this.chavePagamento = crypto.randomUUID();
          this.erroPagamento.set(mensagemDoErro(erro));
        },
      });
  }

  protected pedirConfirmacao(): void {
    this.confirmando.set(true);
  }

  protected desistir(): void {
    this.confirmando.set(false);
  }

  protected liquidar(): void {
    const c = this.contrato();
    if (!c) return;
    this.liquidando.set(true);
    this.erroLiquidacao.set(null);
    this.api
      .liquidar(c.id)
      .pipe(finalize(() => this.liquidando.set(false)))
      .subscribe({
        next: (atualizado) => {
          this.aplicarContrato(atualizado);
          this.confirmando.set(false);
          this.simulacao.set(null);
          this.avisos.sucesso('Contrato liquidado.');
        },
        error: (erro: unknown) => {
          this.confirmando.set(false);
          this.erroLiquidacao.set(mensagemDoErro(erro));
        },
      });
  }

  private aplicarContrato(contrato: Contrato): void {
    this.contrato.set(contrato);
    this.valorPagamento.setValue(contrato.parcelas.find((p) => !p.paga_em)?.valor ?? null);
    this.erroPagamento.set(null);
  }

  private resimular(): void {
    this.dataLiquidacao.setValue(this.dataLiquidacao.value);
  }
}
