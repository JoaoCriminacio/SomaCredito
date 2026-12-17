import { valorDoDetalhe } from '../../core/erros/erro-api';
import { formatarHora } from '../../shared/util/datas';

export function avisoDeReserva(erro: unknown): string {
  const reserva = valorDoDetalhe(erro, 'reserva') as { titular?: string | null; ate?: string | null } | null;
  return reserva?.titular && reserva.ate
    ? `${reserva.titular} está analisando esta proposta até ${formatarHora(reserva.ate)}.`
    : 'Você não está com a análise desta proposta. Assuma a análise para continuar.';
}
