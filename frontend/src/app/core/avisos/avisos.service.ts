import { Service, signal } from '@angular/core';

export type TipoAviso = 'erro' | 'sucesso' | 'info';

export interface Aviso {
  id: number;
  tipo: TipoAviso;
  texto: string;
}

const MAXIMO_NA_TELA = 3;

@Service()
export class AvisosService {
    private proximoId = 1;
    private readonly _avisos = signal<Aviso[]>([]);

    readonly avisos = this._avisos.asReadonly();

    erro(texto: string): void {
        this.mostrar('erro', texto, 8000);
    }

    sucesso(texto: string): void {
        this.mostrar('sucesso', texto, 4000);
    }

    info(texto: string): void {
        this.mostrar('info', texto, 4000);
    }

    fechar(id: number): void {
        this._avisos.update((lista) => lista.filter((a) => a.id !== id));
    }

    private mostrar(tipo: TipoAviso, texto: string, duracaoMs: number): void {
        const id = this.proximoId++;
        this._avisos.update((lista) => [
        ...lista.filter((a) => a.texto !== texto).slice(-(MAXIMO_NA_TELA - 1)),
        { id, tipo, texto },
        ]);
        setTimeout(() => this.fechar(id), duracaoMs);
    }
}
