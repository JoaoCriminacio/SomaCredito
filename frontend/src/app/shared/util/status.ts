export type Status =
  | 'RASCUNHO'
  | 'EM_ANALISE'
  | 'PENDENTE_DOCUMENTACAO'
  | 'AGUARDANDO_GERENTE'
  | 'APROVADA'
  | 'REPROVADA'
  | 'CANCELADA'
  | 'EXPIRADA'
  | 'CONTRATADA';

interface InfoStatus {
  rotulo: string;
  classe: string;
}

export const INFO_STATUS: Readonly<Record<Status, InfoStatus>> = {
  RASCUNHO: { rotulo: 'Rascunho', classe: 'bg-slate-100 text-slate-700' },
  EM_ANALISE: { rotulo: 'Em análise', classe: 'bg-sky-100 text-sky-800' },
  AGUARDANDO_GERENTE: { rotulo: 'Aguardando gerente', classe: 'bg-violet-100 text-violet-800' },
  PENDENTE_DOCUMENTACAO: { rotulo: 'Pendente de documentação', classe: 'bg-amber-100 text-amber-900' },
  APROVADA: { rotulo: 'Aprovada', classe: 'bg-emerald-100 text-emerald-800' },
  REPROVADA: { rotulo: 'Reprovada', classe: 'bg-red-100 text-red-800' },
  CANCELADA: { rotulo: 'Cancelada', classe: 'bg-slate-200 text-slate-700' },
  EXPIRADA: { rotulo: 'Expirada', classe: 'bg-orange-100 text-orange-900' },
  CONTRATADA: { rotulo: 'Contratada', classe: 'bg-emerald-700 text-white' },
};

export const TODOS_OS_STATUS = Object.keys(INFO_STATUS) as Status[];
