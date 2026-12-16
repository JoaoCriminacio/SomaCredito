import { HttpContextToken } from '@angular/common/http';

export const ERRO_TRATADO_NA_TELA = new HttpContextToken<boolean>(() => false);
