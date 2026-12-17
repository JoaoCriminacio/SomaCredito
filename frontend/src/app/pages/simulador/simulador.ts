import { Component, DestroyRef, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { NonNullableFormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { Router } from '@angular/router';
import { EMPTY, catchError, debounceTime, distinctUntilChanged, finalize, map, switchMap, tap } from 'rxjs';
import { AvisosService } from '../../core/avisos/avisos.service';
import { codigoDoErro, mensagemDoErro } from '../../core/erros/erro-api';
import { formatarPercentual, formatarReais, formatarTaxa } from '../../shared/dinheiro/dinheiro';
import { MascaraCpf } from '../../shared/mascaras/mascara-cpf';
import { MascaraMoeda } from '../../shared/mascaras/mascara-moeda';
import { cpfValido, valorEntre } from '../../shared/mascaras/validadores';
import {
  PRAZO_MAXIMO,
  PRAZO_MINIMO,
  ResultadoSimulacao,
  SimulacaoEntrada,
  VALOR_MAXIMO,
  VALOR_MINIMO,
} from './modelos';
import { SimuladorApi } from './simulador.api';
import { motivoLegivel } from '../../shared/util/motivos';
import { formatarData } from '../../shared/util/datas';
import { CronogramaTabela } from '../../shared/cronograma-tabela/cronograma-tabela';

type Campo = 'cpf' | 'valor' | 'prazo' | 'data';

const CAMPO_DO_ERRO: Record<string, Campo> = {
  CPF_INVALIDO: 'cpf',
  ASSOCIADO_NAO_ENCONTRADO: 'cpf',
  VALOR_FORA_LIMITE: 'valor',
  PRAZO_FORA_LIMITE: 'prazo',
  DATA_INVALIDA: 'data',
};

@Component({
  imports: [ReactiveFormsModule, MascaraCpf, MascaraMoeda, CronogramaTabela],
  selector: 'app-simulador',
  templateUrl: './simulador.html',
})
export class Simulador {
  private readonly api = inject(SimuladorApi);
  private readonly router = inject(Router);
  private readonly avisos = inject(AvisosService);

  protected readonly form = inject(NonNullableFormBuilder).group({
    cpf: ['', [Validators.required, cpfValido]],
    valor: ['', [Validators.required, valorEntre(VALOR_MINIMO, VALOR_MAXIMO)]],
    prazo: [12, [Validators.required, Validators.min(PRAZO_MINIMO), Validators.max(PRAZO_MAXIMO)]],
    data: [''],
  });

  protected readonly resultado = signal<ResultadoSimulacao | null>(null);
  protected readonly carregando = signal(false);
  protected readonly criando = signal(false);
  protected readonly erroGeral = signal<string | null>(null);
  protected readonly errosDoServidor = signal<Partial<Record<Campo, string>>>({});
  protected readonly motivoLegivel = motivoLegivel;

  protected readonly limites = { VALOR_MINIMO, VALOR_MAXIMO, PRAZO_MINIMO, PRAZO_MAXIMO };
  protected readonly formatarReais = formatarReais;
  protected readonly formatarPercentual = formatarPercentual;
  protected readonly formatarTaxa = formatarTaxa;
  protected readonly formatarData = formatarData;

  constructor() {
    this.form.valueChanges
      .pipe(
        debounceTime(300),
        map(() => this.entradaAtual()),
        distinctUntilChanged((a, b) => JSON.stringify(a) === JSON.stringify(b)),
        tap(() => {
          this.erroGeral.set(null);
          this.errosDoServidor.set({});
        }),
        switchMap((entrada) => {
          if (this.form.invalid) {
            this.resultado.set(null);
            return EMPTY;
          }
          this.carregando.set(true);
          return this.api.simular(entrada).pipe(
            catchError((erro: unknown) => {
              this.resultado.set(null);
              this.mostrarErro(erro);
              return EMPTY;
            }),
            finalize(() => this.carregando.set(false)),
          );
        }),
        takeUntilDestroyed(),
      )
      .subscribe((resultado) => this.resultado.set(resultado));
  }

  protected criarProposta(): void {
    if (this.form.invalid || !this.resultado()) return;
    this.criando.set(true);
    this.api
      .criarProposta(this.entradaAtual())
      .pipe(finalize(() => this.criando.set(false)))
      .subscribe((proposta) => {
        this.avisos.sucesso('Proposta criada como rascunho.');
        void this.router.navigate(['/propostas', proposta.id]);
      });
  }

  protected erroDoCampo(campo: Campo): string | null {
    const servidor = this.errosDoServidor()[campo];
    if (servidor) return servidor;
    const controle = this.form.controls[campo];
    if (!controle.touched || controle.valid) return null;
    if (controle.hasError('required')) return 'Campo obrigatório.';
    if (controle.hasError('cpf')) return 'CPF inválido.';
    if (controle.hasError('valorEntre')) return `Informe um valor entre ${formatarReais(VALOR_MINIMO)} e ${formatarReais(VALOR_MAXIMO)}.`;
    if (controle.hasError('min') || controle.hasError('max')) return `O prazo deve ser de ${PRAZO_MINIMO} a ${PRAZO_MAXIMO} meses.`;
    return 'Valor inválido.';
  }

  private entradaAtual(): SimulacaoEntrada {
    const v = this.form.getRawValue();
    return {
      cpf: v.cpf,
      valor_solicitado: String(v.valor),
      prazo_meses: v.prazo,
      data_liberacao: v.data || null,
    };
  }

  private mostrarErro(erro: unknown): void {
    const codigo = codigoDoErro(erro);
    const campo = codigo ? CAMPO_DO_ERRO[codigo] : undefined;
    if (campo) {
      this.errosDoServidor.set({ [campo]: mensagemDoErro(erro) });
    } else {
      this.erroGeral.set(mensagemDoErro(erro));
    }
  }
}
