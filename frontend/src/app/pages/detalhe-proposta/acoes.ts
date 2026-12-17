import { Perfil } from '../../core/auth/modelos';
import { Status } from '../../shared/util/status';
import { Acao, PropostaDetalhe } from './modelos';

const FINAIS: readonly Status[] = ['REPROVADA', 'CANCELADA', 'EXPIRADA', 'CONTRATADA'];

export function acoesDisponiveis(d: PropostaDetalhe, perfil: Perfil): Acao[] {
  if (FINAIS.includes(d.status)) return [];
  const acoes: Acao[] = [];

  if (perfil === 'OPERADOR') {
    if (d.status === 'RASCUNHO' && d.criado_por_mim) acoes.push('submeter');
    if (d.status === 'PENDENTE_DOCUMENTACAO') acoes.push('reenviar');
    if (d.status === 'APROVADA') acoes.push('contratar');
  }

  const decide =
    (perfil === 'ANALISTA' && d.status === 'EM_ANALISE') ||
    (perfil === 'GERENTE' && (d.status === 'EM_ANALISE' || d.status === 'AGUARDANDO_GERENTE'));

  if (decide && !d.criado_por_mim) {
    if (d.reservada_por_mim) {
      acoes.push('aprovar', 'reprovar');
      if (d.status === 'EM_ANALISE') acoes.push('pendenciar');
      acoes.push('liberar');
    } else if (!d.reserva) {
      acoes.push('reservar');
    }
  }

  const podeCancelar = d.status === 'RASCUNHO' ? d.criado_por_mim : d.criado_por_mim || perfil === 'GERENTE';
  if (podeCancelar && d.status !== 'AGUARDANDO_GERENTE') acoes.push('cancelar');

  return acoes;
}
