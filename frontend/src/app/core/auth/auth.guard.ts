import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';
import { map } from 'rxjs';
import { AuthService } from './auth.service';
import { Perfil } from './modelos';
import { AvisosService } from '../avisos/avisos.service';

export const authGuard: CanActivateFn = (route, state) => {
  const auth = inject(AuthService);
  const router = inject(Router);

  return auth.restaurar().pipe(
    map((ok) => ok || router.createUrlTree(['/login'], { queryParams: { retorno: state.url } })),
  );
};

export const visitanteGuard: CanActivateFn = () => {
  const auth = inject(AuthService);
  const router = inject(Router);

  return auth.restaurar().pipe(map((logado) => (logado ? router.createUrlTree(['/']) : true)));
};

export function perfilGuard(...perfis: Perfil[]): CanActivateFn {
  return () => {
    const usuario = inject(AuthService).usuario();
    if (usuario !== null && perfis.includes(usuario.perfil)) return true;
    inject(AvisosService).erro('Você não tem acesso a esta tela.');
    return false;
  };
};
