import { HttpParams } from '@angular/common/http';
import { Component, inject, signal } from '@angular/core';
import { takeUntilDestroyed, toSignal } from '@angular/core/rxjs-interop';
import { NonNullableFormBuilder, ReactiveFormsModule } from '@angular/forms';
import { ActivatedRoute, ParamMap, Router } from '@angular/router';
import { EMPTY, Subject, catchError, combineLatest, debounceTime, distinctUntilChanged, map, startWith, switchMap } from 'rxjs';
import { mensagemDoErro } from '../../core/erros/erro-api';
import { formatarDataHora } from '../../shared/util/datas';
import { AdminAuditoriaApi, ItemAuditoria } from './admin-auditoria.api';

const FILTROS = ['entidade', 'acao', 'usuario', 'de', 'ate'] as const;
type Filtro = (typeof FILTROS)[number];

export const ENTIDADES = ['proposta', 'contrato', 'feriado'] as const;

function paraHttpParams(m: ParamMap): HttpParams {
  let params = new HttpParams();
  for (const chave of m.keys) {
    params = params.set(chave, m.get(chave)!);
  }
  return params;
}

@Component({
  imports: [ReactiveFormsModule],
  selector: 'app-admin-auditoria',
  templateUrl: './admin-auditoria.html',
})
export class AdminAuditoria {
  private readonly api = inject(AdminAuditoriaApi);
  private readonly rota = inject(ActivatedRoute);
  private readonly router = inject(Router);
  private readonly recarregar$ = new Subject<void>();

  protected readonly form = inject(NonNullableFormBuilder).group({
    entidade: [''],
    acao: [''],
    usuario: [''],
    de: [''],
    ate: [''],
  });

  protected readonly itens = signal<ItemAuditoria[]>([]);
  protected readonly proximoCursor = signal<string | null>(null);
  protected readonly estado = signal<'carregando' | 'pronto' | 'erro'>('carregando');
  protected readonly erro = signal<string | null>(null);
  protected readonly naPrimeiraPagina = toSignal(
    this.rota.queryParamMap.pipe(map((m) => !m.has('cursor'))),
    { initialValue: true },
  );

  protected readonly entidades = ENTIDADES;
  protected readonly formatarDataHora = formatarDataHora;

  constructor() {
    this.rota.queryParamMap.pipe(takeUntilDestroyed()).subscribe((m) => {
      const valores = Object.fromEntries(FILTROS.map((f) => [f, m.get(f) ?? ''])) as Record<Filtro, string>;
      this.form.patchValue(valores, { emitEvent: false });
    });

    this.form.valueChanges
      .pipe(
        debounceTime(400),
        map(() => {
          const v = this.form.getRawValue();
          return Object.fromEntries(FILTROS.filter((f) => v[f].trim()).map((f) => [f, v[f].trim()]));
        }),
        distinctUntilChanged((a, b) => JSON.stringify(a) === JSON.stringify(b)),
        takeUntilDestroyed(),
      )
      .subscribe((params) => void this.router.navigate([], { queryParams: params }));

    combineLatest([this.rota.queryParamMap, this.recarregar$.pipe(startWith(undefined))])
      .pipe(
        switchMap(([m]) => {
          this.estado.set('carregando');
          this.erro.set(null);
          return this.api.listar(paraHttpParams(m)).pipe(
            catchError((e: unknown) => {
              this.erro.set(mensagemDoErro(e));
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

  protected proximaPagina(): void {
    void this.router.navigate([], { queryParams: { cursor: this.proximoCursor() }, queryParamsHandling: 'merge' });
  }

  protected primeiraPagina(): void {
    void this.router.navigate([], { queryParams: { cursor: null }, queryParamsHandling: 'merge' });
  }

  protected limpar(): void {
    this.form.reset();
  }

  protected tentarNovamente(): void {
    this.recarregar$.next();
  }

  protected json(valor: unknown): string {
    return JSON.stringify(valor, null, 2);
  }
}
