import { describe, expect, it } from 'vitest';
import { centavosParaDecimal, decimalParaCentavos, formatarPercentual, formatarReais, formatarTaxa } from './dinheiro';

describe('dinheiro', () => {
  it('monta o decimal a partir dos dígitos digitados', () => {
    expect(centavosParaDecimal('1000000')).toBe('10000.00');
    expect(centavosParaDecimal('5')).toBe('0.05');
  });

  it('compara em centavos inteiros', () => {
    expect(decimalParaCentavos('150000.00')).toBe(15000000n);
    expect(decimalParaCentavos('0.1') + decimalParaCentavos('0.2')).toBe(decimalParaCentavos('0.3'));
  });

  it('formata reais e percentuais só mexendo no texto', () => {
    expect(formatarReais('916.80')).toBe('R$ 916,80');
    expect(formatarReais('150000.00')).toBe('R$ 150.000,00');
    expect(formatarPercentual('0.0189')).toBe('1,89%');
    expect(formatarPercentual('0.3500')).toBe('35,00%');
    expect(formatarTaxa('1.50')).toBe('1,50%');
    expect(formatarTaxa(null)).toBe('—');
  });
});
