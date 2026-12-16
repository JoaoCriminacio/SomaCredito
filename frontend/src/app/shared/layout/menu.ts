import { Perfil } from '../../core/auth/modelos';

export interface ItemMenu {
  rotulo: string;
  rota: string;
  perfis: readonly Perfil[];
}

export const ITENS_MENU: readonly ItemMenu[] = [
  { rotulo: 'Simulador', rota: '/simulador', perfis: ['OPERADOR'] },
  { rotulo: 'Propostas', rota: '/propostas', perfis: ['OPERADOR', 'ANALISTA', 'GERENTE'] },
  { rotulo: 'Feriados', rota: '/admin/feriados', perfis: ['ADMIN'] },
  { rotulo: 'Auditoria', rota: '/admin/auditoria', perfis: ['ADMIN'] },
];
