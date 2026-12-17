import { Status } from '../../shared/util/status';

export interface EventoProposta {
  id: number;
  tipo: string;
  proposta_id: string;
  status: Status;
  versao: number;
  reserva: { titular: string; ate: string } | null;
}

export type EstadoConexao = 'desconectado' | 'conectando' | 'conectado' | 'reconectando';
