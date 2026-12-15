import re

FORMATO_CPF = re.compile(r"\d{3}\.?\d{3}\.?\d{3}-?\d{2}", re.ASCII)


def normalizar_cpf(cpf: str) -> str:
    return cpf.replace(".", "").replace("-", "")


def cpf_valido(cpf: str) -> bool:
    if not FORMATO_CPF.fullmatch(cpf):
        return False

    digitos = [int(c) for c in normalizar_cpf(cpf)]
    if len(set(digitos)) == 1:
        return False

    soma = sum(digitos[k] * (10 - k) for k in range(9))
    resto = (soma * 10) % 11
    dv1 = 0 if resto == 10 else resto
    if dv1 != digitos[9]:
        return False

    soma = sum(digitos[k] * (11 - k) for k in range(10))
    resto = (soma * 10) % 11
    dv2 = 0 if resto == 10 else resto
    return dv2 == digitos[10]


def mascarar_cpf(cpf: str) -> str:
    d = normalizar_cpf(cpf)
    return f"***.{d[3:6]}.{d[6:9]}-**"


def formatar_cpf(cpf: str) -> str:
    d = normalizar_cpf(cpf)
    return f"{d[:3]}.{d[3:6]}.{d[6:9]}-{d[9:]}"
