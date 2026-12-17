import { Component, computed, inject, signal } from '@angular/core';
import { NonNullableFormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { finalize } from 'rxjs';
import { AvisosService } from '../../core/avisos/avisos.service';
import { mensagemDoErro } from '../../core/erros/erro-api';
import { formatarData } from '../../shared/util/datas';
import { Feriado, AdminFeriadosApi } from './admin-feriados.api';

@Component({
  imports: [ReactiveFormsModule],
  selector: 'app-admin-feriados',
  templateUrl: './admin-feriados.html',
})
export class AdminFeriados {
  private readonly api = inject(AdminFeriadosApi);
  private readonly avisos = inject(AvisosService);

  protected readonly feriados = signal<Feriado[]>([]);
  protected readonly estado = signal<'carregando' | 'pronto' | 'erro'>('carregando');
  protected readonly anoFiltro = signal('');

  protected readonly anos = computed(() =>
    [...new Set(this.feriados().map((f) => f.data.slice(0, 4)))].sort(),
  );
  protected readonly visiveis = computed(() => {
    const ano = this.anoFiltro();
    return ano ? this.feriados().filter((f) => f.data.startsWith(ano)) : this.feriados();
  });

  protected readonly form = inject(NonNullableFormBuilder).group({
    data: ['', Validators.required],
    descricao: ['', [Validators.required, Validators.maxLength(100), Validators.pattern(/\S/)]],
  });
  protected readonly salvando = signal(false);
  protected readonly erroForm = signal<string | null>(null);

  protected readonly confirmandoRemocao = signal<string | null>(null);
  protected readonly removendo = signal<string | null>(null);

  protected readonly formatarData = formatarData;

  constructor() {
    this.api.listar().subscribe({
      next: (lista) => {
        this.feriados.set(lista);
        this.estado.set('pronto');
      },
      error: () => this.estado.set('erro'),
    });
  }

  protected adicionar(): void {
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }
    this.salvando.set(true);
    this.erroForm.set(null);
    const { data, descricao } = this.form.getRawValue();

    this.api
      .criar({ data, descricao: descricao.trim() })
      .pipe(finalize(() => this.salvando.set(false)))
      .subscribe({
        next: (criado) => {
          this.feriados.update((lista) => [...lista, criado].sort((a, b) => a.data.localeCompare(b.data)));
          this.form.reset();
          this.avisos.sucesso(`Feriado de ${formatarData(criado.data)} cadastrado.`);
        },
        error: (erro: unknown) => this.erroForm.set(mensagemDoErro(erro)),
      });
  }

  protected remover(data: string): void {
    this.removendo.set(data);
    this.api
      .remover(data)
      .pipe(finalize(() => this.removendo.set(null)))
      .subscribe(() => {
        this.feriados.update((lista) => lista.filter((f) => f.data !== data));
        this.confirmandoRemocao.set(null);
        this.avisos.sucesso(`Feriado de ${formatarData(data)} removido.`);
      });
  }

  protected invalido(campo: 'data' | 'descricao'): boolean {
    const controle = this.form.controls[campo];
    return controle.invalid && controle.touched;
  }
}
