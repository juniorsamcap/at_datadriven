"""Acesso aos dados abertos da StatsBomb.

Etapa 1 do enunciado: uma função simples que recebe a ID de uma partida
e devolve os dados brutos dela.
"""

import warnings

from statsbombpy import sb

# Como uso só os dados abertos, não tenho login. A biblioteca avisa isso
# a cada chamada, e o aviso só atrapalha a leitura do terminal.
warnings.filterwarnings("ignore", message="credentials were not supplied")


def buscar_eventos_da_partida(id_partida: int):
    """Aqui eu busco todos os eventos de uma partida e devolvo do jeito que vêm.

    O resultado é uma tabela do pandas (DataFrame) em que cada linha é um
    evento do jogo: passe, finalização, desarme, cartão e assim por diante.
    """
    if not isinstance(id_partida, int) or id_partida <= 0:
        raise ValueError("A ID da partida precisa ser um número inteiro positivo.")

    # Pego qualquer erro da biblioteca (ID que não existe, sem internet etc.)
    # e devolvo uma mensagem mais clara para quem chamou a função.
    try:
        eventos = sb.events(match_id=id_partida)
    except Exception as erro:
        raise ValueError(f"Não consegui buscar a partida {id_partida}: {erro}") from erro

    if eventos.empty:
        raise ValueError(f"A partida {id_partida} não tem eventos nos dados abertos.")

    return eventos