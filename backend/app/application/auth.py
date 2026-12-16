import hashlib
import os
import secrets
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import bcrypt
import jwt
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.erros import ErroDominio
from app.infra.modelos import SessaoModelo, UsuarioModelo

JWT_SECRET = os.environ["JWT_SECRET"]
JWT_ALGORITMO = "HS256"
DURACAO_ACCESS = timedelta(minutes=15)
DURACAO_REFRESH = timedelta(days=7)


@dataclass(frozen=True)
class DadosUsuario:
    nome: str
    perfil: str
    codigo_agencia: str | None


@dataclass(frozen=True)
class Tokens:
    access_token: str
    refresh_token: str
    usuario: DadosUsuario


@dataclass(frozen=True)
class UsuarioAutenticado:
    id: uuid.UUID
    perfil: str
    codigo_agencia: str | None
    sessao_id: uuid.UUID


def _agora() -> datetime:
    return datetime.now(UTC)


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _nao_autenticado() -> ErroDominio:
    return ErroDominio("NAO_AUTENTICADO", "Credenciais inválidas ou sessão encerrada.")


def _emitir_tokens(sessao: Session, usuario: UsuarioModelo) -> Tokens:
    refresh = secrets.token_urlsafe(32)
    registro = SessaoModelo(
        id=uuid.uuid4(),
        usuario_id=usuario.id,
        token_hash=_hash_token(refresh),
        expira_em=_agora() + DURACAO_REFRESH,
    )
    sessao.add(registro)

    access = jwt.encode(
        {
            "sub": str(usuario.id),
            "perfil": usuario.perfil,
            "agencia": usuario.codigo_agencia,
            "sid": str(registro.id),
            "exp": _agora() + DURACAO_ACCESS,
        },
        JWT_SECRET,
        algorithm=JWT_ALGORITMO,
    )
    return Tokens(
        access_token=access,
        refresh_token=refresh,
        usuario=DadosUsuario(
            nome=usuario.nome,
            perfil=usuario.perfil,
            codigo_agencia=usuario.codigo_agencia,
        ),
    )


def login(sessao: Session, login: str, senha: str) -> Tokens:
    usuario = sessao.scalar(select(UsuarioModelo).where(UsuarioModelo.login == login))
    if (
        usuario is None
        or not usuario.ativo
        or usuario.perfil == "SISTEMA"
        or not bcrypt.checkpw(senha.encode(), usuario.senha_hash.encode())
    ):
        raise _nao_autenticado()
    tokens = _emitir_tokens(sessao, usuario)
    sessao.commit()
    return tokens


def renovar(sessao: Session, refresh_token: str) -> Tokens:
    registro = sessao.scalar(
        select(SessaoModelo)
        .where(SessaoModelo.token_hash == _hash_token(refresh_token))
        .with_for_update()
    )
    if (
        registro is None
        or registro.revogada_em is not None
        or registro.expira_em <= _agora()
    ):
        raise _nao_autenticado()

    usuario = sessao.get(UsuarioModelo, registro.usuario_id)
    if usuario is None or not usuario.ativo:
        raise _nao_autenticado()

    registro.revogada_em = _agora()
    tokens = _emitir_tokens(sessao, usuario)
    sessao.commit()
    return tokens


def logout(sessao: Session, usuario: UsuarioAutenticado) -> None:
    registro = sessao.get(SessaoModelo, usuario.sessao_id)
    if registro is not None and registro.revogada_em is None:
        registro.revogada_em = _agora()
    sessao.commit()


def autenticar_token(sessao: Session, token: str) -> UsuarioAutenticado:
    try:
        dados = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITMO])
    except jwt.ExpiredSignatureError:
        raise ErroDominio("TOKEN_EXPIRADO", "O token de acesso expirou.") from None
    except jwt.InvalidTokenError:
        raise _nao_autenticado() from None

    registro = sessao.get(SessaoModelo, uuid.UUID(dados["sid"]))
    if registro is None or registro.revogada_em is not None:
        raise _nao_autenticado()

    return UsuarioAutenticado(
        id=uuid.UUID(dados["sub"]),
        perfil=dados["perfil"],
        codigo_agencia=dados["agencia"],
        sessao_id=registro.id,
    )
