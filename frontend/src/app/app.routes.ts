import { inject } from '@angular/core';
import { Routes } from '@angular/router';
import { authGuard, perfilGuard, visitanteGuard } from './core/auth/auth.guard';
import { Layout } from './shared/layout/layout';
import { AuthService } from './core/auth/auth.service';

export const routes: Routes = [
    {
      path: 'login',
      canActivate: [visitanteGuard],
      loadComponent: () => import('./pages/login/login').then((m) => m.Login),
    },
    {
    path: '',
    component: Layout,
    canActivate: [authGuard],
    children: [
      {
        path: '',
        pathMatch: 'full',
        redirectTo: () => (inject(AuthService).usuario()?.perfil === 'ADMIN' ? 'admin/feriados' : 'propostas'),
      },
      {
        path: 'admin/feriados',
        canActivate: [perfilGuard('ADMIN')],
        loadComponent: () => import('./pages/admin-feriados/admin-feriados').then((m) => m.AdminFeriados),
      },
      {
        path: 'admin/auditoria',
        canActivate: [perfilGuard('ADMIN')],
        loadComponent: () => import('./pages/admin-auditoria/admin-auditoria').then((m) => m.AdminAuditoria),
      },
      {
        path: 'simulador',
        canActivate: [perfilGuard('OPERADOR')],
        loadComponent: () => import('./pages/simulador/simulador').then((m) => m.Simulador),
      },
      {
        path: 'propostas',
        canActivate: [perfilGuard('OPERADOR', 'ANALISTA', 'GERENTE')],
        loadComponent: () => import('./pages/lista-propostas/lista-propostas').then((m) => m.ListaPropostas),
      },
      {
        path: 'propostas/:id',
        canActivate: [perfilGuard('OPERADOR', 'ANALISTA', 'GERENTE')],
        loadComponent: () => import('./pages/detalhe-proposta/detalhe-proposta').then((m) => m.DetalheProposta),
      },
      {
        path: 'contratos/:id',
        canActivate: [perfilGuard('OPERADOR', 'ANALISTA', 'GERENTE')],
        loadComponent: () => import('./pages/detalhe-contrato/detalhe-contrato').then((m) => m.DetalheContrato),
      },
    ],
  },
  { path: '**', redirectTo: '' },
];
