import { Dialog } from '@angular/cdk/dialog';
import { HttpErrorResponse } from '@angular/common/http';
import { Component, computed, inject, input, signal } from '@angular/core';
import { takeUntilDestroyed, toObservable } from '@angular/core/rxjs-interop';
import { RouterLink } from '@angular/router';
import { EMPTY, Observable, catchError, filter, finalize, forkJoin, interval, map, switchMap, tap } from 'rxjs';
import { AuthService } from '../../core/auth/auth.service';
import { AvisosService } from '../../core/avisos/avisos.service';
import { codigoDoErro, detalhesDoErro, mensagemDoErro } from '../../core/erros/erro-api';
import { EventosService } from '../../core/eventos/eventos.service';
import { EventoProposta } from '../../core/eventos/modelos';
import { CronogramaTabela } from '../../shared/cronograma-tabela/cronograma-tabela';
import { formatarData, formatarDataHora, formatarHora } from '../../shared/util/datas';
import { formatarPercentual, formatarReais, formatarTaxa } from '../../shared/dinheiro/dinheiro';
import { motivoLegivel } from '../../shared/util/motivos';
import { INFO_STATUS } from '../../shared/util/status';
import { acoesDisponiveis } from './acoes';
import { Acao, ESTILO_ACAO, ItemHistorico, PropostaDetalhe, ROTULO_ACAO, ReservaResposta, SUCESSO_ACAO } from './modelos';
import { DadosMotivo, MotivoDialogo } from './motivo-dialogo/motivo-dialogo';
import { DetalhePropostaApi } from './detalhe-proposta.api';

type AcaoComTexto = 'reprovar' | 'pendenciar' | 'cancelar';

@Component({
  imports: [RouterLink, CronogramaTabela],
  selector: 'app-detalhe-proposta',
  templateUrl: './detalhe-proposta.html',
})
export class DetalheProposta {
  readonly id = input.required<string>();

  private readonly api = inject(DetalhePropostaApi);
  private readonly auth = inject(AuthService);
  private readonly dialog = inject(Dialog);
  private readonly avisos = inject(AvisosService);
  private readonly eventos = inject(EventosService);

  protected readonly detalhe = signal<PropostaDetalhe | null>(null);
  protected readonly historico = signal<ItemHistorico[]>([]);
  protected readonly estado = signal<'carregando' | 'pronto' | 'nao-encontrada' | 'erro'>('carregando');
  protected readonly executando = signal<Acao | null>(null);
  protected readonly aviso = signal<string | null>(null);
  protected readonly alteradaPorOutro = signal(false);

  private readonly diferencaRelogio = signal(0);
  private readonly agoraNavegador = signal(Date.now());

  protected readonly restanteReservaMs = computed(() => {
    const ate = this.detalhe()?.reserva?.ate;
    if (!ate) {
      return 0;
    }
    return Math.max(0, Date.parse(ate) - (this.agoraNavegador() + this.diferencaRelogio()));
  });

  protected readonly restanteReserva = computed(() => {
    const segundos = Math.ceil(this.restanteReservaMs() / 1000);
    return `${Math.floor(segundos / 60)}:${String(segundos % 60).padStart(2, '0')}`;
  });

  protected readonly acoes = computed(() => {
    const d = this.detalhe();
    const usuario = this.auth.usuario();
    return d && usuario ? acoesDisponiveis(d, usuario.perfil) : [];
  });

  protected readonly infoStatus = INFO_STATUS;
  protected readonly rotuloAcao = ROTULO_ACAO;
  protected readonly estiloAcao = ESTILO_ACAO;
  protected readonly formatarReais = formatarReais;
  protected readonly formatarPercentual = formatarPercentual;
  protected readonly formatarTaxa = formatarTaxa;
  protected readonly formatarData = formatarData;
  protected readonly formatarDataHora = formatarDataHora;
  protected readonly formatarHora = formatarHora;
  protected readonly motivoLegivel = motivoLegivel;

  constructor() {
    toObservable(this.id)
      .pipe(
        switchMap((id) => {
          this.estado.set('carregando');
          return this.carregar(id).pipe(
            catchError((erro: unknown) => {
              const naoExiste = erro instanceof HttpErrorResponse && erro.status === 404;
              this.estado.set(naoExiste ? 'nao-encontrada' : 'erro');
              return EMPTY;
            }),
          );
        }),
        takeUntilDestroyed(),
      )
      .subscribe();

    interval(1000)
      .pipe(takeUntilDestroyed())
      .subscribe(() => {
        const antes = this.restanteReservaMs();
        this.agoraNavegador.set(Date.now());
        if (antes > 0 && this.restanteReservaMs() === 0) this.recarregar().subscribe();
      });

    this.eventos.eventos$
      .pipe(
        filter((evento) => evento.proposta_id === this.id()),
        takeUntilDestroyed(),
      )
      .subscribe((evento) => this.aoReceberEvento(evento));
  }

  protected executarAcao(acao: Acao): void {
    const d = this.detalhe();
    if (!d) return;
    switch (acao) {
      case 'reprovar':
        this.abrirMotivo(acao, 'motivo', { titulo: 'Reprovar proposta', rotulo: 'Motivo da reprovação', textoConfirmar: 'Reprovar', obrigatorio: true, tamanhoMinimo: 20 });
        return;
      case 'pendenciar':
        this.abrirMotivo(acao, 'descricao', { titulo: 'Pedir documentação', rotulo: 'O que está faltando', textoConfirmar: 'Registrar pendência', obrigatorio: true });
        return;
      case 'cancelar':
        this.abrirMotivo(acao, 'motivo', { titulo: 'Cancelar proposta', rotulo: 'Motivo do cancelamento', textoConfirmar: 'Cancelar proposta', obrigatorio: d.status !== 'RASCUNHO' });
        return;
      case 'reservar':
        this.rodar(acao, this.api.reservar(d.id).pipe(tap((r) => this.aplicarReserva(r))));
        return;
      case 'liberar':
        this.rodar(
          acao,
          this.api.liberar(d.id).pipe(
            tap(() => this.detalhe.update((x) => x && { ...x, reserva: null, reservada_por_mim: false })),
          ),
        );
        return;
      case 'contratar':
        this.rodar(acao, this.api.contratar(d.id, d.versao).pipe(switchMap(() => this.recarregar())));
        return;
      default:
        this.rodar(acao, this.api.executar(d.id, acao, d.versao).pipe(switchMap(() => this.recarregar())));
    }
  }

  protected recarregarManual(): void {
    this.recarregar().subscribe();
  }

  private carregar(id: string): Observable<PropostaDetalhe> {
    return forkJoin([this.api.detalhar(id), this.api.historico(id)]).pipe(
      tap(([detalhe, historico]) => {
        this.diferencaRelogio.set(Date.parse(detalhe.agora_servidor) - Date.now());
        this.detalhe.set(detalhe);
        this.historico.set(historico);
        this.alteradaPorOutro.set(false);
        this.estado.set('pronto');
      }),
      map(([detalhe]) => detalhe),
    );
  }

  private recarregar(): Observable<PropostaDetalhe> {
    return this.carregar(this.id());
  }

  private rodar(acao: Acao, operacao: Observable<unknown>): void {
    this.executando.set(acao);
    this.aviso.set(null);
    operacao.pipe(finalize(() => this.executando.set(null))).subscribe({
      next: () => this.avisos.sucesso(SUCESSO_ACAO[acao]),
      error: (erro: unknown) => this.tratarErroDeAcao(erro),
    });
  }

  private abrirMotivo(
    acao: AcaoComTexto,
    campo: 'motivo' | 'descricao',
    textos: Pick<DadosMotivo, 'titulo' | 'rotulo' | 'textoConfirmar' | 'obrigatorio' | 'tamanhoMinimo'>,
  ): void {
    this.aviso.set(null);
    const ref = this.dialog.open<boolean, DadosMotivo>(MotivoDialogo, {
      width: '32rem',
      maxWidth: 'calc(100vw - 2rem)',
      ariaLabelledBy: 'titulo-dialogo',
      data: {
        ...textos,
        executar: (texto) => {
          this.executando.set(acao);
          return this.api
            .executar(this.id(), acao, this.detalhe()!.versao, { [campo]: texto || null })
            .pipe(
              switchMap(() => this.recarregar()),
              finalize(() => this.executando.set(null)),
            );
        },
        recarregar: () => this.recarregar(),
      },
    });
    ref.closed.subscribe((confirmado) => {
      if (confirmado) this.avisos.sucesso(SUCESSO_ACAO[acao]);
    });
  }

  private aplicarReserva(r: ReservaResposta): void {
    this.diferencaRelogio.set(Date.parse(r.agora_servidor) - Date.now());
    this.detalhe.update(
      (d) => d && { ...d, reserva: { titular: r.titular, ate: r.reservada_ate }, reservada_por_mim: true },
    );
  }

  private tratarErroDeAcao(erro: unknown): void {
    const codigo = codigoDoErro(erro);
    if (codigo === 'CONFLITO_VERSAO') {
      this.recarregar().subscribe((d) =>
        this.aviso.set(
          `Outra pessoa alterou esta proposta. Os dados abaixo já foram atualizados: ela agora está "${INFO_STATUS[d.status].rotulo}".`,
        ),
      );
    } else if (codigo === 'PROPOSTA_RESERVADA') {
      const detalhes = detalhesDoErro(erro) as { titular?: string; ate?: string } | null;
      this.aviso.set(
        `${detalhes?.titular ?? 'Outra pessoa'} está analisando esta proposta até ${formatarHora(detalhes?.ate)}.`,
      );
    } else {
      this.avisos.erro(mensagemDoErro(erro));
    }
  }

  private aoReceberEvento(evento: EventoProposta): void {
    const d = this.detalhe();
    if (!d || this.executando()) return;
    if (evento.versao > d.versao) {
      this.alteradaPorOutro.set(true);
      return;
    }
    this.detalhe.set({
      ...d,
      reserva: evento.reserva,
      reservada_por_mim: evento.reserva ? d.reservada_por_mim : false,
    });
  }
}
