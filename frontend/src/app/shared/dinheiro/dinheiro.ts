export function centavosParaDecimal(digitos: string): string {
  const d = digitos.padStart(3, '0');
  const inteiro = d.slice(0, -2).replace(/^0+(?=\d)/, '');
  return `${inteiro}.${d.slice(-2)}`;
}

export function decimalParaCentavos(valor: string): bigint {
  const [inteiro, centavos = ''] = valor.split('.');
  return BigInt(inteiro + centavos.padEnd(2, '0').slice(0, 2));
}

export function exibirDecimal(valor: string, casas = 2): string {
  const negativo = valor.startsWith('-');
  const [inteiro, fracao = ''] = valor.replace('-', '').split('.');
  const milhar = inteiro.replace(/\B(?=(\d{3})+(?!\d))/g, '.');
  const decimais = casas > 0 ? `,${fracao.padEnd(casas, '0').slice(0, casas)}` : '';
  return `${negativo ? '-' : ''}${milhar}${decimais}`;
}

export function formatarReais(valor: string | null | undefined): string {
  return valor ? `R$ ${exibirDecimal(valor)}` : '—';
}

export function formatarPercentual(fracao: string | null | undefined, casas = 2): string {
  if (!fracao) return '—';
  const negativo = fracao.startsWith('-');
  const [inteiro, decimais = ''] = fracao.replace('-', '').split('.');
  const d = decimais.padEnd(2 + casas, '0');
  const novoInteiro = BigInt(inteiro + d.slice(0, 2)).toString();
  return `${negativo ? '-' : ''}${exibirDecimal(`${novoInteiro}.${d.slice(2)}`, casas)}%`;
}

export function formatarTaxa(percentual: string | null | undefined, casas = 2): string {
  return percentual ? `${exibirDecimal(percentual, casas)}%` : '—';
}
