import { HttpErrorResponse } from '@angular/common/http';
import { Component, computed, inject, input, signal } from '@angular/core';
import { NonNullableFormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { Router } from '@angular/router';
import { AuthService } from '../../core/auth/auth.service';
import { mensagemDoErro } from '../../core/erros/erro-api';

function retornoSeguro(valor: string | undefined): string {
  return valor && valor.startsWith('/') && !valor.startsWith('//') ? valor : '/';
}

@Component({
  imports: [ReactiveFormsModule],
  selector: 'app-login',
  templateUrl: './login.html',
})
export class Login {
  private readonly auth = inject(AuthService);
  private readonly router = inject(Router);

  readonly retorno = input<string>();
  readonly motivo = input<string>();

  protected readonly form = inject(NonNullableFormBuilder).group({
    login: ['', Validators.required],
    senha: ['', Validators.required],
  });

  protected readonly enviando = signal(false);
  protected readonly erro = signal<string | null>(null);
  protected readonly sessaoExpirada = computed(() => this.motivo() === 'expirada');

  protected entrar(): void {
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }

    this.enviando.set(true);
    this.erro.set(null);
    const { login, senha } = this.form.getRawValue();

    this.auth.entrar(login, senha).subscribe({
      next: () => void this.router.navigateByUrl(retornoSeguro(this.retorno()), { replaceUrl: true }),
      error: (erro: unknown) => {
        this.enviando.set(false);
        this.erro.set(
          erro instanceof HttpErrorResponse && erro.status === 401
            ? 'Usuário ou senha inválidos.'
            : mensagemDoErro(erro),
        );
      },
    });
  }

  protected invalido(campo: 'login' | 'senha'): boolean {
    const controle = this.form.controls[campo];
    return controle.invalid && controle.touched;
  }
}
