import { Routes } from '@angular/router';
import { authGuard, perfilGuard, visitanteGuard } from './core/auth/auth.guard';
import { Layout } from './shared/layout/layout';

export const routes: Routes = [
    {
      path: 'login',
      canActivate: [visitanteGuard],
      loadComponent: () => import('./features/login/login').then((m) => m.Login),
    },
    {
    path: '',
    component: Layout,
    canActivate: [authGuard],
    children: [
      {
        path: 'simulador',
        canActivate: [perfilGuard('OPERADOR')],
        loadComponent: () => import('./features/simulador/simulador').then((m) => m.Simulador),
      },
    ],
  },
  { path: '**', redirectTo: '' },
];
