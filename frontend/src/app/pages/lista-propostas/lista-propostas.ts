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
import { formatarDataHora, formatarHora } from '../../shared/util/datas';
import { formatarReais } from '../../shared/dinheiro/dinheiro';
import { MascaraCpf } from '../../shared/mascaras/mascara-cpf';
import { MascaraMoeda } from '../../shared/mascaras/mascara-moeda';
import { INFO_STATUS, Status, TODOS_OS_STATUS } from '../../shared/util/status';
import { ListaPropostasApi } from './lista-propostas.api';
import { lerFiltros, mesmosParams, paraHttpParams, paraQueryParams } from './lista-propostas-url';
import { FAIXAS, ItemPropostas, ORDENACAO_PADRAO, ORDENACOES, SEM_FAIXA } from './modelos';
import { EventosService } from '../../core/eventos/eventos.service';
import { EventoProposta } from '../../core/eventos/modelos';

@Component({
  imports: [ReactiveFormsModule, RouterLink, MascaraCpf, MascaraMoeda],
  selector: 'app-lista-propostas',
  templateUrl: './lista-propostas.html',
})
export class ListaPropostas {
  private readonly api = inject(ListaPropostasApi);
  private readonly rota = inject(ActivatedRoute);
  private readonly router = inject(Router);
  private readonly eventos = inject(EventosService);
  private pendentes: EventoProposta[] = [];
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
  protected readonly novas = signal<ReadonlySet<string>>(new Set());
  protected readonly foraDoFiltro = signal<ReadonlySet<string>>(new Set());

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
              this.pendentes = []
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
        this.novas.set(new Set());
        this.foraDoFiltro.set(new Set());
        this.estado.set('pronto');

        const pendentes = this.pendentes;
        this.pendentes = [];
        pendentes.forEach((evento) => this.aplicarEvento(evento));
      });

      this.eventos.eventos$.pipe(takeUntilDestroyed()).subscribe((evento) => {
        if (this.estado() === 'carregando') {
          this.pendentes.push(evento);
        } else {
          this.aplicarEvento(evento);
        }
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

  protected atualizarLista(): void {
    this.recarregar$.next();
  }

  private aplicarEvento(evento: EventoProposta): void {
    const item = this.itens().find((i) => i.id === evento.proposta_id);

    if (!item) {
      if (this.passaNoFiltroDeStatus(evento.status)) {
        this.novas.update((ids) => new Set(ids).add(evento.proposta_id));
      }
      return;
    }

    if (evento.versao < item.versao) return;

    this.itens.update((lista) =>
      lista.map((i) =>
        i.id === evento.proposta_id
          ? { ...i, status: evento.status, versao: evento.versao, reserva: evento.reserva }
          : i,
      ),
    );

    this.foraDoFiltro.update((ids) => {
      const novo = new Set(ids);
      if (this.passaNoFiltroDeStatus(evento.status)) {
        novo.delete(evento.proposta_id);
      } else {
        novo.add(evento.proposta_id);
      }
      return novo;
    });
  }

  private passaNoFiltroDeStatus(status: Status): boolean {
    const filtro = this.form.controls.status.value;
    return filtro.length === 0 || filtro.includes(status);
  }
}
