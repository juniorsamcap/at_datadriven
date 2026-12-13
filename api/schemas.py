"""Modelos do Pydantic que descrevem o que a API recebe e o que ela devolve.

O FastAPI usa estes modelos para validar os dados de entrada, montar a
resposta e gerar a documentação automática em /docs.
"""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


# ---------- Dados de entrada ----------

class PedidoDeResumo(BaseModel):
    """Dados que preciso para resumir ou narrar uma partida."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {"match_id": 3888705, "estilo": "resumo"},
                {"match_id": 3888705, "estilo": "humoristico"},
            ]
        }
    )

    match_id: int = Field(
        gt=0,
        description="ID da partida na StatsBomb. A final de 1958, por exemplo, é 3888705.",
    )
    estilo: Literal["resumo", "formal", "humoristico", "tecnico"] = Field(
        default="resumo",
        description=(
            "'resumo' devolve um resumo direto dos fatos. "
            "Os outros três devolvem a narração no estilo escolhido."
        ),
    )


class PedidoDePerfil(BaseModel):
    """Dados que preciso para montar o perfil de um jogador em uma partida."""

    model_config = ConfigDict(
        str_strip_whitespace=True,
        json_schema_extra={"examples": [{"match_id": 3888705, "jogador": "Pelé"}]},
    )

    match_id: int = Field(
        gt=0,
        description="ID da partida na StatsBomb.",
    )
    jogador: str = Field(
        min_length=2,
        description="Nome ou apelido do jogador. Não precisa de acento nem de letra maiúscula.",
    )


# ---------- Partes da resposta ----------

class Gol(BaseModel):
    """Um gol marcado no tempo regular ou na prorrogação."""

    minuto: int = Field(description="Minuto do gol, do jeito que a StatsBomb registrou.")
    periodo: int = Field(description="1 e 2 são o tempo regular. 3 e 4 são a prorrogação.")
    time: str = Field(description="Time que fez o gol.")
    jogador: str = Field(description="Jogador que fez o gol.")
    assistencia: str | None = Field(
        default=None,
        description="Jogador que deu a assistência, quando houve.",
    )
    penalti: bool = Field(description="Verdadeiro quando o gol saiu de um pênalti durante o jogo.")
    origem: str = Field(description="Como a jogada começou, por exemplo Regular Play ou From Corner.")
    contra: bool = Field(description="Verdadeiro quando foi gol contra. O gol conta para o adversário.")


class Cartao(BaseModel):
    """Um cartão mostrado durante a partida."""

    minuto: int = Field(description="Minuto do cartão.")
    periodo: int = Field(description="Período da partida em que o cartão saiu.")
    time: str = Field(description="Time do jogador que levou o cartão.")
    jogador: str = Field(description="Jogador que levou o cartão.")
    cartao: str = Field(description="Tipo do cartão, como a StatsBomb registrou.")


class Totais(BaseModel):
    """Contagem de gols separada por fase, para ninguém confundir o placar."""

    gols_tempo_regular: int = Field(description="Gols no tempo regular.")
    gols_prorrogacao: int = Field(description="Gols na prorrogação.")
    gols_do_jogo: int = Field(description="Soma dos gols do tempo regular e da prorrogação.")
    penaltis_convertidos: int = Field(
        description="Pênaltis convertidos na disputa. Eles não entram nos gols do jogo."
    )


# ---------- Dados de saída ----------

class RespostaDoResumo(BaseModel):
    """Resposta do endpoint /match_summary."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "match_id": 3888705,
                    "estilo": "resumo",
                    "resultado": "Brazil 5 x 2 Sweden.",
                    "vencedor": "Brazil",
                    "totais": {
                        "gols_tempo_regular": 7,
                        "gols_prorrogacao": 0,
                        "gols_do_jogo": 7,
                        "penaltis_convertidos": 0,
                    },
                    "gols": [
                        {
                            "minuto": 4,
                            "periodo": 1,
                            "time": "Sweden",
                            "jogador": "Nils Liedholm",
                            "assistencia": "Agne Simonsson",
                            "penalti": False,
                            "origem": "Regular Play",
                            "contra": False,
                        }
                    ],
                    "cartoes": [],
                    "texto": "O Brasil venceu a Suécia por 5 a 2 na final da Copa de 1958.",
                }
            ]
        }
    )

    match_id: int = Field(description="ID da partida pedida.")
    estilo: str = Field(description="Estilo usado no texto.")
    resultado: str = Field(description="Frase do resultado, montada pelo código.")
    vencedor: str | None = Field(default=None, description="Time vencedor. Fica vazio se não houve.")
    totais: Totais
    gols: list[Gol]
    cartoes: list[Cartao]
    texto: str = Field(description="Texto escrito pelo LLM a partir dos fatos da partida.")


class RespostaDoPerfil(BaseModel):
    """Resposta do endpoint /player_profile."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "match_id": 3888705,
                    "nome": "Édson Arantes do Nascimento",
                    "apelido": "Pelé",
                    "time": "Brazil",
                    "camisa": 10,
                    "minutos_jogados": 91,
                    "passes": 51,
                    "passes_certos": 39,
                    "finalizacoes": 7,
                    "gols": 2,
                    "desarmes": 1,
                }
            ]
        }
    )

    match_id: int = Field(description="ID da partida pedida.")
    nome: str = Field(description="Nome completo do jogador.")
    apelido: str | None = Field(default=None, description="Apelido do jogador, quando existe.")
    time: str = Field(description="Time do jogador na partida.")
    camisa: int | None = Field(default=None, description="Número da camisa.")
    minutos_jogados: int = Field(description="Minutos em campo, contando o tempo regular e a prorrogação.")
    passes: int = Field(description="Total de passes.")
    passes_certos: int = Field(description="Passes que chegaram a um companheiro.")
    finalizacoes: int = Field(description="Chutes ao gol, incluindo os que não acertaram o alvo.")
    gols: int = Field(description="Gols marcados.")
    desarmes: int = Field(description="Desarmes feitos.")