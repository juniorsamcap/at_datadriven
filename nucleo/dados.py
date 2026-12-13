"""Acesso aos dados abertos da StatsBomb.

Etapa 1 do enunciado: uma função simples que recebe a ID de uma partida
e devolve os dados brutos dela. Na etapa 4 eu acrescentei a escalação,
que traz o apelido e os minutos de cada jogador.
"""

import warnings

import pandas as pd
from statsbombpy import sb

# Como uso só os dados abertos, não tenho login. A biblioteca avisa isso
# a cada chamada, e o aviso só atrapalha a leitura do terminal.
warnings.filterwarnings("ignore", message="credentials were not supplied")


def _conferir_id(id_partida: int):
    """Confiro se a ID é um número inteiro positivo."""
    if not isinstance(id_partida, int) or id_partida <= 0:
        raise ValueError("A ID da partida precisa ser um número inteiro positivo.")


def buscar_eventos_da_partida(id_partida: int):
    """Aqui eu busco todos os eventos de uma partida e devolvo do jeito que vêm.

    O resultado é uma tabela do pandas (DataFrame) em que cada linha é um
    evento do jogo: passe, finalização, desarme, cartão e assim por diante.
    """
    _conferir_id(id_partida)

    # Pego qualquer erro da biblioteca (ID que não existe, sem internet etc.)
    # e devolvo uma mensagem mais clara para quem chamou a função.
    try:
        eventos = sb.events(match_id=id_partida)
    except Exception as erro:
        raise ValueError(f"Não consegui buscar a partida {id_partida}: {erro}") from erro

    if eventos.empty:
        raise ValueError(f"A partida {id_partida} não tem eventos nos dados abertos.")

    return eventos


def buscar_escalacoes_da_partida(id_partida: int):
    """Busco a escalação dos dois times e junto tudo em uma tabela só.

    Cada linha é um jogador, com o apelido, a camisa e as posições em que
    jogou (com o minuto de entrada e de saída). Acrescento a coluna 'time'.
    """
    _conferir_id(id_partida)

    try:
        escalacoes = sb.lineups(match_id=id_partida)
    except Exception as erro:
        raise ValueError(f"Não consegui buscar a escalação da partida {id_partida}: {erro}") from erro

    tabelas = []
    for time, tabela in escalacoes.items():
        tabela = tabela.copy()
        tabela["time"] = time
        tabelas.append(tabela)

    if not tabelas:
        raise ValueError(f"A partida {id_partida} não tem escalação nos dados abertos.")

    return pd.concat(tabelas, ignore_index=True)