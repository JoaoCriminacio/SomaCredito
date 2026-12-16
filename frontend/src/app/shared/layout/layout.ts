import { Component, computed, inject } from '@angular/core';
import { RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { AuthService } from '../../core/auth/auth.service';
import { NOMES_PERFIL } from '../../core/auth/modelos';
import { ITENS_MENU } from './menu';

@Component({
  imports: [RouterOutlet, RouterLink, RouterLinkActive],
  selector: 'app-layout',
  templateUrl: './layout.html',
})
export class Layout {
  private readonly auth = inject(AuthService);

  protected readonly usuario = this.auth.usuario;
  protected readonly nomesPerfil = NOMES_PERFIL;

  protected readonly itens = computed(() => {
    const usuario = this.usuario();
    return usuario ? ITENS_MENU.filter((item) => item.perfis.includes(usuario.perfil)) : [];
  });

  protected sair(): void {
    this.auth.sair();
  }
}
