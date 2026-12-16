import { Service, computed, signal } from '@angular/core';
import { Usuario } from './modelos';

@Service()
export class AuthService {
    private readonly _usuario = signal<Usuario | null>(null);

    readonly usuario = this._usuario.asReadonly();
    readonly logado = computed(() => this._usuario() !== null);

    sair(): void {
        this._usuario.set(null);
    }
}
