import { Routes } from '@angular/router';
import { authGuard } from './core/auth/auth.guard';
import { Layout } from './shared/layout/layout';

export const routes: Routes = [
    {
      path: 'login',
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
