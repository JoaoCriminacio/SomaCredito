import { Component, inject, signal } from '@angular/core';
import { takeUntilDestroyed, toSignal } from '@angular/core/rxjs-interop';
import { NonNullableFormBuilder, ReactiveFormsModule } from '@angular/forms';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import {
  EMPTY,
  Subject,
  catchError,
  combineLatest,
  debounceTime,
  distinctUntilChanged,
  map,
  skip,
  startWith,
  switchMap,
} from 'rxjs';
import { formatarDataHora, formatarHora } from '../../shared/datas';
import { formatarReais } from '../../shared/dinheiro/dinheiro';
import { MascaraCpf } from '../../shared/mascaras/mascara-cpf';
import { MascaraMoeda } from '../../shared/mascaras/mascara-moeda';
import { INFO_STATUS, Status, TODOS_OS_STATUS } from '../../shared/status';
import { PropostasApi } from './propostas.api';
import { lerFiltros, mesmosParams, paraHttpParams, paraQueryParams } from './propostas-url';
import { FAIXAS, ItemPropostas, ORDENACAO_PADRAO, ORDENACOES, SEM_FAIXA } from './modelos';

@Component({
  imports: [ReactiveFormsModule, RouterLink, MascaraCpf, MascaraMoeda],
  selector: 'app-propostas',
  templateUrl: './propostas.html',
})
export class Propostas {
  private readonly api = inject(PropostasApi);
  private readonly rota = inject(ActivatedRoute);
  private readonly router = inject(Router);
  private readonly recarregar$ = new Subject<void>();

  protected readonly form = inject(NonNullableFormBuilder).group({
    status: [[] as Status[]],
    faixa: [''],
    valor_min: [null as string | null],
    valor_max: [null as string | null],
    criada_de: [''],
    criada_ate: [''],
    ordenacao: [ORDENACAO_PADRAO as string],
    cpf: [''],
  });

  protected readonly itens = signal<ItemPropostas[]>([]);
  protected readonly proximoCursor = signal<string | null>(null);
  protected readonly estado = signal<'carregando' | 'pronto' | 'erro'>('carregando');
  protected readonly naPrimeiraPagina = toSignal(
    this.rota.queryParamMap.pipe(map((m) => !m.has('cursor'))),
    { initialValue: true },
  );

  protected readonly todosOsStatus = TODOS_OS_STATUS;
  protected readonly infoStatus = INFO_STATUS;
  protected readonly faixas = FAIXAS;
  protected readonly semFaixa = SEM_FAIXA;
  protected readonly ordenacoes = ORDENACOES;
  protected readonly formatarReais = formatarReais;
  protected readonly formatarDataHora = formatarDataHora;
  protected readonly formatarHora = formatarHora;

  constructor() {
    this.rota.queryParamMap
      .pipe(takeUntilDestroyed())
      .subscribe((m) => this.form.patchValue(lerFiltros(m), { emitEvent: false }));

    this.form.valueChanges
      .pipe(
        debounceTime(400),
        map(() => paraQueryParams(this.form.getRawValue())),
        distinctUntilChanged(mesmosParams),
        takeUntilDestroyed(),
      )
      .subscribe((params) => void this.router.navigate([], { queryParams: params }));

    const cpf$ = this.form.controls.cpf.valueChanges.pipe(
      startWith(this.form.controls.cpf.value),
      map((cpf) => (cpf?.length === 11 ? cpf : '')),
      distinctUntilChanged(),
    );
    cpf$.pipe(skip(1), takeUntilDestroyed()).subscribe(() => this.irParaPrimeiraPagina());

    combineLatest([this.rota.queryParamMap, cpf$, this.recarregar$.pipe(startWith(undefined))])
      .pipe(
        debounceTime(0),
        switchMap(([m, cpf]) => {
          this.estado.set('carregando');
          return this.api.listar(paraHttpParams(m, cpf)).pipe(
            catchError(() => {
              this.estado.set('erro');
              return EMPTY;
            }),
          );
        }),
        takeUntilDestroyed(),
      )
      .subscribe((pagina) => {
        this.itens.set(pagina.itens);
        this.proximoCursor.set(pagina.proximo_cursor);
        this.estado.set('pronto');
      });
  }

  protected alternarStatus(status: Status, marcado: boolean): void {
    const atual = this.form.controls.status.value;
    this.form.controls.status.setValue(
      marcado ? [...atual, status] : atual.filter((s) => s !== status),
    );
  }

  protected proximaPagina(): void {
    void this.router.navigate([], {
      queryParams: { cursor: this.proximoCursor() },
      queryParamsHandling: 'merge',
    });
  }

  protected irParaPrimeiraPagina(): void {
    if (!this.naPrimeiraPagina()) {
      void this.router.navigate([], { queryParams: { cursor: null }, queryParamsHandling: 'merge' });
    }
  }

  protected limparFiltros(): void {
    this.form.reset();
  }

  protected tentarNovamente(): void {
    this.recarregar$.next();
  }
}
