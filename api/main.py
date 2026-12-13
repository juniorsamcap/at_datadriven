"""API do projeto: resumo e narração de partidas e perfil de jogadores.

Para rodar, na raiz do projeto:
    uvicorn api.main:app --reload

A documentação interativa fica em http://127.0.0.1:8000/docs
"""

from fastapi import FastAPI, HTTPException

from api.schemas import (
    PedidoDePerfil,
    PedidoDeResumo,
    RespostaDoPerfil,
    RespostaDoResumo,
)
from nucleo.llm import ErroDoLLM
from nucleo.narracao import narrar_partida
from nucleo.partida import carregar_partida
from nucleo.perfil import montar_perfil_do_jogador
from nucleo.resumo import gerar_resumo_da_partida

DESCRICAO = """
API que montei para analisar partidas de futebol com os dados abertos da StatsBomb.

* **/match_summary**: resumo ou narração da partida (formal, humorístico ou técnico).
  Os fatos e as contagens são calculados pelo código, e o Gemini só escreve o texto.
* **/player_profile**: perfil de um jogador na partida, com passes, finalizações,
  desarmes e minutos jogados.

Fonte dos dados: [StatsBomb Open Data](https://github.com/statsbomb/open-data).
"""

app = FastAPI(
    title="Análise de Partidas de Futebol",
    description=DESCRICAO,
    version="1.0.0",
)

# O erro de um jogador ambíguo lista todos os nomes que combinam com a busca.
# Quando a busca é muito curta essa lista fica enorme, então eu corto a mensagem.
LIMITE_DA_MENSAGEM = 300


def _encurtar(mensagem: str) -> str:
    if len(mensagem) <= LIMITE_DA_MENSAGEM:
        return mensagem
    return mensagem[:LIMITE_DA_MENSAGEM].rstrip() + "..."


def _buscar_partida(match_id: int) -> dict:
    """Carrega a partida e transforma o erro de dados em uma resposta 404."""
    try:
        return carregar_partida(match_id)
    except ValueError as erro:
        raise HTTPException(status_code=404, detail=_encurtar(str(erro))) from erro


@app.post(
    "/match_summary",
    response_model=RespostaDoResumo,
    summary="Resume ou narra uma partida",
    responses={
        404: {"description": "Não consegui carregar a partida com esse ID."},
        503: {"description": "O LLM está indisponível ou o limite gratuito acabou."},
    },
)
def match_summary(pedido: PedidoDeResumo):
    """Devolve o resultado, os gols, os cartões e um texto sobre a partida.

    Com o estilo `resumo` o texto é um resumo direto dos fatos. Com `formal`,
    `humoristico` ou `tecnico` o texto é uma narração naquele estilo.
    """
    partida = _buscar_partida(pedido.match_id)
    principais = partida["principais"]

    try:
        if pedido.estilo == "resumo":
            texto = gerar_resumo_da_partida(principais, partida["apelidos"])
        else:
            texto = narrar_partida(principais, partida["apelidos"], pedido.estilo)
    except ErroDoLLM as erro:
        raise HTTPException(status_code=503, detail=str(erro)) from erro

    return RespostaDoResumo(
        match_id=pedido.match_id,
        estilo=pedido.estilo,
        resultado=principais["resumo_do_resultado"],
        vencedor=principais["vencedor"],
        totais=principais["totais"],
        gols=partida["gols"],
        cartoes=partida["cartoes"],
        texto=texto,
    )


@app.post(
    "/player_profile",
    response_model=RespostaDoPerfil,
    summary="Monta o perfil de um jogador em uma partida",
    responses={
        400: {"description": "Jogador não encontrado, ou nome que combina com mais de um jogador."},
        404: {"description": "Não consegui carregar a partida com esse ID."},
    },
)
def player_profile(pedido: PedidoDePerfil):
    """Devolve passes, finalizações, gols, desarmes e minutos jogados do jogador.

    Dá para buscar pelo nome ou pelo apelido, sem se preocupar com acento
    ou letra maiúscula.
    """
    partida = _buscar_partida(pedido.match_id)

    try:
        perfil = montar_perfil_do_jogador(
            partida["eventos"], partida["escalacoes"], pedido.jogador
        )
    except ValueError as erro:
        raise HTTPException(status_code=400, detail=_encurtar(str(erro))) from erro

    return RespostaDoPerfil(match_id=pedido.match_id, **perfil)