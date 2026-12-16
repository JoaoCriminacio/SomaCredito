import { HttpErrorResponse } from '@angular/common/http';
import { Service, inject, signal } from '@angular/core';
import { Subject } from 'rxjs';
import { AuthService } from '../auth/auth.service';
import { EstadoConexao, EventoProposta } from './modelos';

const URL_EVENTOS = '/api/v1/eventos';
const ESPERA_INICIAL_MS = 2000;
const ESPERA_MAXIMA_MS = 30000;

@Service()
export class EventosService {
    private readonly auth = inject(AuthService);
    private readonly _eventos = new Subject<EventoProposta>();
    private readonly _estado = signal<EstadoConexao>('desconectado');

    private fonte: EventSource | null = null;
    private ultimoId: string | null = null;
    private espera = ESPERA_INICIAL_MS;
    private temporizador: ReturnType<typeof setTimeout> | null = null;
    private ativo = false;

    readonly eventos$ = this._eventos.asObservable();
    readonly estado = this._estado.asReadonly();

    conectar(): void {
        if (this.ativo) return;
        this.ativo = true;
        this._estado.set('conectando');
        this.abrir();
    }

    desconectar(): void {
        this.ativo = false;
        this.limparTemporizador();
        this.fonte?.close();
        this.fonte = null;
        this.ultimoId = null;
        this.espera = ESPERA_INICIAL_MS;
        this._estado.set('desconectado');
    }

    private abrir(): void {
        const token = this.auth.token();
        if (!this.ativo || !token) return;
        this.fonte?.close();

        const params = new URLSearchParams({ token });
        if (this.ultimoId) params.set('last_event_id', this.ultimoId);
        const fonte = new EventSource(`${URL_EVENTOS}?${params.toString()}`);
        this.fonte = fonte;

        fonte.onopen = () => {
            this.espera = ESPERA_INICIAL_MS;
            this._estado.set('conectado');
        };

        fonte.onmessage = (mensagem: MessageEvent<string>) => {
            if (mensagem.lastEventId) this.ultimoId = mensagem.lastEventId;
            try {
                const dados = JSON.parse(mensagem.data) as Omit<EventoProposta, 'id'>;
                this._eventos.next({ ...dados, id: Number(mensagem.lastEventId) });
            } catch {
                // mensagem malformada: ignora, a próxima chega normalmente
            }
        };

        fonte.onerror = () => {
            if (fonte.readyState === EventSource.CLOSED) {
                fonte.close();
                this.agendarReconexao();
            } else {
                this._estado.set('reconectando');
            }
        };
    }

    private agendarReconexao(): void {
        if (!this.ativo) return;
        this._estado.set('reconectando');
        this.limparTemporizador();

        this.temporizador = setTimeout(() => {
        this.auth.renovar().subscribe({
            next: () => this.abrir(),
            error: (erro: unknown) => {
                const servidorFora =
                    erro instanceof HttpErrorResponse && (erro.status === 0 || erro.status >= 500);
                if (servidorFora) {
                    this.espera = Math.min(this.espera * 2, ESPERA_MAXIMA_MS);
                    this.agendarReconexao();
                } else {
                    this.auth.encerrarSessaoExpirada();
                }
            },
        });
        }, this.espera);
    }

    private limparTemporizador(): void {
        if (this.temporizador !== null) {
            clearTimeout(this.temporizador);
            this.temporizador = null;
        }
    }
}
