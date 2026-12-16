import { AbstractControl, ValidationErrors, ValidatorFn } from '@angular/forms';
import { decimalParaCentavos } from '../dinheiro/dinheiro';

export function cpfValido(controle: AbstractControl<string>): ValidationErrors | null {
  const cpf = controle.value ?? '';
  if (!cpf) return null;
  if (!/^\d{11}$/.test(cpf) || /^(\d)\1{10}$/.test(cpf)) return { cpf: true };
  const digito = (tamanho: number): number => {
    let soma = 0;
    for (let i = 0; i < tamanho; i++) {
      soma += Number(cpf[i]) * (tamanho + 1 - i);
    }
    const resto = (soma * 10) % 11;
    return resto === 10 ? 0 : resto;
  };
  return digito(9) === Number(cpf[9]) && digito(10) === Number(cpf[10]) ? null : { cpf: true };
}

export function valorEntre(minimo: string, maximo: string): ValidatorFn {
  const min = decimalParaCentavos(minimo);
  const max = decimalParaCentavos(maximo);
  return (controle) => {
    const valor = controle.value as string | null;
    if (!valor) return null;
    const centavos = decimalParaCentavos(valor);
    return centavos < min || centavos > max ? { valorEntre: { minimo, maximo } } : null;
  };
}
