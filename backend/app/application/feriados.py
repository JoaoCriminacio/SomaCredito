from datetime import date

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.application.auditoria import ContextoRequisicao, registrar_auditoria
from app.domain.erros import ErroDominio
from app.infra.modelos import FeriadoModelo


def listar(sessao: Session, ano: int | None = None) -> list[FeriadoModelo]:
    consulta = select(FeriadoModelo).order_by(FeriadoModelo.data)
    if ano is not None:
        consulta = consulta.where(
            FeriadoModelo.data >= date(ano, 1, 1),
            FeriadoModelo.data <= date(ano, 12, 31),
        )
    return list(sessao.scalars(consulta))


def criar(
    sessao: Session, contexto: ContextoRequisicao, data: date, descricao: str
) -> FeriadoModelo:
    inserido = sessao.scalar(
        insert(FeriadoModelo)
        .values(data=data, descricao=descricao)
        .on_conflict_do_nothing(index_elements=[FeriadoModelo.data])
        .returning(FeriadoModelo.data)
    )
    if inserido is None:
        raise ErroDominio(
            "FERIADO_JA_CADASTRADO",
            "Já existe um feriado nesta data.",
            [{"campo": "data", "valor": data.isoformat()}],
        )

    registrar_auditoria(
        sessao,
        contexto,
        acao="FERIADO_CRIADO",
        entidade="feriado",
        entidade_id=data.isoformat(),
        depois={"data": data, "descricao": descricao},
    )
    sessao.commit()
    return sessao.get(FeriadoModelo, data)


def remover(sessao: Session, contexto: ContextoRequisicao, data: date) -> None:
    feriado = sessao.get(FeriadoModelo, data, with_for_update=True)
    if feriado is None:
        raise ErroDominio("NAO_ENCONTRADO", "Feriado não encontrado.")

    registrar_auditoria(
        sessao,
        contexto,
        acao="FERIADO_REMOVIDO",
        entidade="feriado",
        entidade_id=data.isoformat(),
        antes={"data": feriado.data, "descricao": feriado.descricao},
    )
    sessao.delete(feriado)
    sessao.commit()
