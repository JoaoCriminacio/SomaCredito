import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from app.application import relogio
from app.application.associados import buscar_por_cpf
from app.application.auditoria import ContextoRequisicao, registrar_auditoria
from app.application.auth import UsuarioAutenticado
from app.domain.cpf import mascarar_cpf
from app.domain.dinheiro import arredondar
from app.domain.simulacao import validar_entrada
from app.infra.modelos import AssociadoModelo, PropostaModelo


def criar_proposta(
    sessao: Session,
    usuario: UsuarioAutenticado,
    contexto: ContextoRequisicao,
    cpf: str,
    valor: Decimal,
    prazo: int,
    data_liberacao: date | None,
) -> tuple[PropostaModelo, AssociadoModelo]:
    associado = buscar_por_cpf(sessao, cpf, "ASSOCIADO_NAO_ENCONTRADO")
    validar_entrada(valor, prazo, data_liberacao, relogio.hoje(sessao))
    valor = arredondar(valor)

    proposta = PropostaModelo(
        id=uuid.uuid4(),
        codigo_agencia=usuario.codigo_agencia,
        associado_id=associado.id,
        criado_por=usuario.id,
        status="RASCUNHO",
        versao=1,
        valor_solicitado=valor,
        prazo_meses=prazo,
        data_liberacao=data_liberacao,
        criado_em=relogio.agora(sessao),
    )
    sessao.add(proposta)
    registrar_auditoria(
        sessao,
        contexto,
        acao="PROPOSTA_CRIADA",
        entidade="proposta",
        entidade_id=str(proposta.id),
        depois={
            "status": "RASCUNHO",
            "cpf": mascarar_cpf(associado.cpf),
            "valor_solicitado": valor,
            "prazo_meses": prazo,
            "data_liberacao": data_liberacao,
        },
    )
    sessao.commit()
    return proposta, associado
