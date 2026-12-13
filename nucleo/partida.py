"""Carrega uma partida uma única vez e guarda o resultado na memória.

Buscar os dados na StatsBomb leva alguns segundos. Como a API e o Streamlit
vão pedir a mesma partida várias vezes, eu guardo o resultado e reaproveito.
"""

from functools import lru_cache

from nucleo.dados import buscar_escalacoes_da_partida, buscar_eventos_da_partida
from nucleo.eventos import identificar_eventos_principais
from nucleo.resumo import montar_apelidos


def _juntar_das_fases(principais: dict, chave: str) -> list:
    """Junta os gols (ou cartões) do tempo regular e da prorrogação em uma lista só."""
    lista = []
    for fase in ("tempo_regular", "prorrogacao"):
        if principais[fase]:
            lista += principais[fase][chave]
    return lista


@lru_cache(maxsize=8)
def carregar_partida(id_partida: int) -> dict:
    """Busca e organiza tudo que preciso de uma partida.

    Quem chamar esta função não deve alterar o dicionário devolvido, porque
    ele é o mesmo objeto que fica guardado na memória para as próximas chamadas.
    """
    eventos = buscar_eventos_da_partida(id_partida)
    escalacoes = buscar_escalacoes_da_partida(id_partida)
    principais = identificar_eventos_principais(eventos)

    return {
        "eventos": eventos,
        "escalacoes": escalacoes,
        "principais": principais,
        "apelidos": montar_apelidos(escalacoes),
        "gols": _juntar_das_fases(principais, "gols"),
        "cartoes": _juntar_das_fases(principais, "cartoes"),
    }