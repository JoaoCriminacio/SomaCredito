import { Routes } from '@angular/router';
import { authGuard, visitanteGuard } from './core/auth/auth.guard';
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
    children: [],
  },
  { path: '**', redirectTo: '' },
];
