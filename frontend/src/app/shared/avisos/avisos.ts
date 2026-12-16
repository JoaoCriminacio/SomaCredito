import { Component, computed, inject } from '@angular/core';
import { AvisosService } from '../../core/avisos/avisos.service';

@Component({
  imports: [],
  selector: 'app-avisos',
  templateUrl: './avisos.html',
})
export class Avisos {
  protected readonly servico = inject(AvisosService);

  protected readonly erros = computed(() =>
    this.servico.avisos().filter((a) => a.tipo === 'erro'),
  );

  protected readonly outros = computed(() =>
    this.servico.avisos().filter((a) => a.tipo !== 'erro'),
  );
}
