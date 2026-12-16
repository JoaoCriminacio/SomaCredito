import { Component, DestroyRef, computed, effect, inject, untracked } from '@angular/core';
import { RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { AuthService } from '../../core/auth/auth.service';
import { NOMES_PERFIL } from '../../core/auth/modelos';
import { ITENS_MENU } from './menu';
import { EventosService } from '../../core/eventos/eventos.service';
import { Perfil } from '../../core/auth/modelos';

const PERFIS_TEMPO_REAL: readonly Perfil[] = ['OPERADOR', 'ANALISTA', 'GERENTE'];

@Component({
  imports: [RouterOutlet, RouterLink, RouterLinkActive],
  selector: 'app-layout',
  templateUrl: './layout.html',
})
export class Layout {
  private readonly auth = inject(AuthService);
  private readonly eventos = inject(EventosService);

  protected readonly usuario = this.auth.usuario;
  protected readonly nomesPerfil = NOMES_PERFIL;
  
  protected readonly estadoTempoReal = this.eventos.estado;
  protected readonly acompanhaFila = computed(() => {
    const perfil = this.usuario()?.perfil;
    return perfil !== undefined && PERFIS_TEMPO_REAL.includes(perfil);
  });

  protected readonly itens = computed(() => {
    const usuario = this.usuario();
    return usuario ? ITENS_MENU.filter((item) => item.perfis.includes(usuario.perfil)) : [];
  });

  protected sair(): void {
    this.auth.sair();
  }

  constructor() {
    effect(() => {
      const acompanha = this.acompanhaFila();
      untracked(() => (acompanha ? this.eventos.conectar() : this.eventos.desconectar()));
    });
    inject(DestroyRef).onDestroy(() => this.eventos.desconectar());
  }
}
