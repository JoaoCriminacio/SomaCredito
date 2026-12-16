from tests.integracao.apoio import API, SENHA, autenticar, fazer_login

CAMPOS_ERRO = {"codigo", "mensagem", "detalhes", "request_id"}


def test_login_com_sucesso(cliente):
    tokens = fazer_login(cliente, "operador1")
    assert tokens["access_token"]
    assert tokens["refresh_token"]
    assert tokens["usuario"]["perfil"] == "OPERADOR"
    assert tokens["usuario"]["nome"] == "Operador 1"


def test_login_com_senha_errada(cliente):
    r = cliente.post(
        f"{API}/auth/login", json={"login": "operador1", "senha": "errada"}
    )
    assert r.status_code == 401
    assert r.json()["codigo"] == "NAO_AUTENTICADO"


def test_usuario_sistema_nao_faz_login(cliente):
    r = cliente.post(f"{API}/auth/login", json={"login": "sistema", "senha": SENHA})
    assert r.status_code == 401


def test_refresh_rotaciona_e_invalida_o_antigo(cliente):
    antigo = fazer_login(cliente, "operador1")["refresh_token"]

    r1 = cliente.post(f"{API}/auth/refresh", json={"refresh_token": antigo})
    assert r1.status_code == 200
    assert r1.json()["refresh_token"] != antigo

    r2 = cliente.post(f"{API}/auth/refresh", json={"refresh_token": antigo})
    assert r2.status_code == 401


def test_logout_invalida_access_e_refresh(cliente):
    tokens = fazer_login(cliente, "operador1")
    cabecalho = {"Authorization": f"Bearer {tokens['access_token']}"}

    assert cliente.post(f"{API}/auth/logout", headers=cabecalho).status_code == 204
    assert cliente.post(f"{API}/auth/logout", headers=cabecalho).status_code == 401
    r = cliente.post(
        f"{API}/auth/refresh", json={"refresh_token": tokens["refresh_token"]}
    )
    assert r.status_code == 401


def test_rota_protegida_sem_token_segue_formato_padrao(cliente):
    r = cliente.get(f"{API}/associados", params={"cpf": "52998224725"})
    assert r.status_code == 401
    assert set(r.json().keys()) == CAMPOS_ERRO
    assert r.json()["request_id"]
    assert "x-request-id" in r.headers


def test_perfil_sem_permissao(cliente):
    r = cliente.get(
        f"{API}/associados",
        params={"cpf": "52998224725"},
        headers=autenticar(cliente, "admin"),
    )
    assert r.status_code == 403
    assert r.json()["codigo"] == "SEM_PERMISSAO"


def test_cors_aceita_origem_configurada(cliente):
    r = cliente.options(
        f"{API}/health/live",
        headers={
            "Origin": "http://localhost:8080",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert r.headers.get("access-control-allow-origin") == "http://localhost:8080"


def test_cors_recusa_origem_desconhecida(cliente):
    r = cliente.options(
        f"{API}/health/live",
        headers={
            "Origin": "http://site-malicioso.example",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert "access-control-allow-origin" not in r.headers
