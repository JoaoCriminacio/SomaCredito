export type Perfil = 'OPERADOR' | 'ANALISTA' | 'GERENTE' | 'ADMIN';

export interface Usuario {
  nome: string;
  perfil: Perfil;
  codigo_agencia: string | null;
}

export const NOMES_PERFIL: Record<Perfil, string> = {
  OPERADOR: 'Operador',
  ANALISTA: 'Analista',
  GERENTE: 'Gerente',
  ADMIN: 'Administrador',
}
