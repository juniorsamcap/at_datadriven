"""Estatísticas de todos os jogadores da partida reunidas em uma tabela.

Essa tabela alimenta a lista de jogadores, os gráficos e a comparação entre
dois jogadores. Eu reaproveito o perfil que já monto para um jogador só, para
não repetir as mesmas contas em outro lugar.
"""

from functools import lru_cache

import pandas as pd

from nucleo.partida import carregar_partida
from nucleo.perfil import montar_perfil_do_jogador

COLUNAS = [
    "nome_curto",
    "nome",
    "time",
    "camisa",
    "minutos_jogados",
    "passes",
    "passes_certos",
    "finalizacoes",
    "gols",
    "desarmes",
]


def montar_tabela_de_jogadores(eventos: pd.DataFrame, escalacoes: pd.DataFrame) -> pd.DataFrame:
    """Monta uma linha por jogador que entrou em campo na partida.

    O nome_curto é o apelido, quando existe, ou o nome completo. Se algum nome
    der conflito na busca, eu deixo esse jogador de fora em vez de derrubar a
    tabela inteira.
    """
    linhas = []
    for nome in escalacoes["player_name"]:
        try:
            perfil = montar_perfil_do_jogador(eventos, escalacoes, nome)
        except ValueError:
            continue

        if perfil["minutos_jogados"] > 0:
            perfil["nome_curto"] = perfil["apelido"] or perfil["nome"]
            linhas.append(perfil)

    if not linhas:
        return pd.DataFrame(columns=COLUNAS)

    tabela = pd.DataFrame(linhas)[COLUNAS]
    tabela["camisa"] = tabela["camisa"].astype("Int64")
    return tabela.sort_values(["time", "camisa"]).reset_index(drop=True)


@lru_cache(maxsize=8)
def tabela_da_partida(id_partida: int) -> pd.DataFrame:
    """Devolve a tabela de jogadores de uma partida, guardada na memória.

    Quem usar não deve alterar a tabela devolvida, porque ela é a mesma que
    fica guardada para as próximas chamadas.
    """
    partida = carregar_partida(id_partida)
    return montar_tabela_de_jogadores(partida["eventos"], partida["escalacoes"])