from pydantic import BaseModel


class LoginEntrada(BaseModel):
    login: str
    senha: str


class RefreshEntrada(BaseModel):
    refresh_token: str


class TokensSaida(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int = 900
