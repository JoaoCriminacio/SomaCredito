import { Directive, ElementRef, forwardRef, inject } from '@angular/core';
import { ControlValueAccessor, NG_VALUE_ACCESSOR } from '@angular/forms';

function exibirCpf(digitos: string): string {
  return digitos
    .replace(/^(\d{3})(\d)/, '$1.$2')
    .replace(/^(\d{3})\.(\d{3})(\d)/, '$1.$2.$3')
    .replace(/\.(\d{3})(\d{1,2})$/, '.$1-$2');
}

@Directive({
  selector: 'input[appCpf]',
  host: {
    inputmode: 'numeric',
    autocomplete: 'off',
    maxlength: '14',
    '(input)': 'aoDigitar()',
    '(blur)': 'aoSair()',
  },
  providers: [{ provide: NG_VALUE_ACCESSOR, useExisting: forwardRef(() => MascaraCpf), multi: true }],
})
export class MascaraCpf implements ControlValueAccessor {
  private readonly input = inject<ElementRef<HTMLInputElement>>(ElementRef).nativeElement;
  private avisarMudanca: (valor: string) => void = () => undefined;
  private avisarToque: () => void = () => undefined;

  writeValue(valor: string | null): void {
    this.input.value = valor ? exibirCpf(valor) : '';
  }

  registerOnChange(fn: (valor: string) => void): void {
    this.avisarMudanca = fn;
  }

  registerOnTouched(fn: () => void): void {
    this.avisarToque = fn;
  }

  setDisabledState(desabilitado: boolean): void {
    this.input.disabled = desabilitado;
  }

  protected aoDigitar(): void {
    const digitos = this.input.value.replace(/\D/g, '').slice(0, 11);
    this.input.value = exibirCpf(digitos);
    this.avisarMudanca(digitos);
  }

  protected aoSair(): void {
    this.avisarToque();
  }
}
