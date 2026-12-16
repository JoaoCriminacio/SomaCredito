import { Directive, ElementRef, forwardRef, inject } from '@angular/core';
import { ControlValueAccessor, NG_VALUE_ACCESSOR } from '@angular/forms';
import { centavosParaDecimal, exibirDecimal } from '../dinheiro/dinheiro';

const MAXIMO_DIGITOS = 12;

@Directive({
  selector: 'input[appMoeda]',
  host: {
    inputmode: 'numeric',
    autocomplete: 'off',
    '(input)': 'aoDigitar()',
    '(blur)': 'aoSair()',
  },
  providers: [{ provide: NG_VALUE_ACCESSOR, useExisting: forwardRef(() => MascaraMoeda), multi: true }],
})
export class MascaraMoeda implements ControlValueAccessor {
  private readonly input = inject<ElementRef<HTMLInputElement>>(ElementRef).nativeElement;
  private avisarMudanca: (valor: string | null) => void = () => undefined;
  private avisarToque: () => void = () => undefined;

  writeValue(valor: string | null): void {
    this.input.value = valor ? exibirDecimal(valor) : '';
  }

  registerOnChange(fn: (valor: string | null) => void): void {
    this.avisarMudanca = fn;
  }

  registerOnTouched(fn: () => void): void {
    this.avisarToque = fn;
  }

  setDisabledState(desabilitado: boolean): void {
    this.input.disabled = desabilitado;
  }

  protected aoDigitar(): void {
    const digitos = this.input.value.replace(/\D/g, '').replace(/^0+/, '').slice(0, MAXIMO_DIGITOS);
    const valor = digitos ? centavosParaDecimal(digitos) : null;
    this.input.value = valor ? exibirDecimal(valor) : '';
    this.avisarMudanca(valor);
  }

  protected aoSair(): void {
    this.avisarToque();
  }
}
