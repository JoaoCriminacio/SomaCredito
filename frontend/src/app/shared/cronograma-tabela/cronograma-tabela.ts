import { Component, input } from '@angular/core';
import { formatarData } from '../util/datas';
import { formatarReais } from '../dinheiro/dinheiro';

export interface ParcelaCronograma {
  numero: number;
  vencimento: string;
  valor: string;
  juros: string;
  amortizacao: string;
  saldo: string;
}

@Component({
  imports: [],
  selector: 'app-cronograma-tabela',
  templateUrl: './cronograma-tabela.html',
})
export class CronogramaTabela {
  readonly parcelas = input.required<readonly ParcelaCronograma[]>();
  readonly legenda = input('Cronograma de parcelas');

  protected readonly formatarReais = formatarReais;
  protected readonly formatarData = formatarData;
}
