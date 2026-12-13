"""Perfil de jogador.

Etapa 4 do enunciado: nome, passes, finalizações, desarmes e minutos jogados.
Os números saem dos eventos da partida e os minutos saem da escalação.
"""

import unicodedata

from nucleo.eventos import PERIODO_DOS_PENALTIS


def _sem_acento(texto: str) -> str:
    """Tiro os acentos e deixo em minúsculas, para a busca não depender de como digitei."""
    decomposto = unicodedata.normalize("NFKD", texto)
    return "".join(letra for letra in decomposto if not unicodedata.combining(letra)).lower()


def _apelido_ou_none(jogador):
    """Nem todo jogador tem apelido. Quando não tem, devolvo None."""
    apelido = jogador["player_nickname"]
    return apelido if isinstance(apelido, str) else None


def listar_jogadores(escalacoes) -> list[dict]:
    """Devolvo os jogadores da partida, para a pessoa poder escolher na interface."""
    jogadores = []
    for _, jogador in escalacoes.sort_values(["time", "jersey_number"]).iterrows():
        jogadores.append({
            "nome": jogador["player_name"],
            "apelido": _apelido_ou_none(jogador),
            "time": jogador["time"],
            "camisa": int(jogador["jersey_number"]),
        })
    return jogadores


def buscar_jogador(escalacoes, texto: str):
    """Procuro o jogador pelo nome ou pelo apelido, sem se importar com acento ou maiúscula.

    Se não achar ninguém, ou se achar mais de um, aviso com uma mensagem clara.
    """
    busca = _sem_acento(texto.strip())
    if not busca:
        raise ValueError("Digite o nome do jogador.")

    achados = []
    for _, jogador in escalacoes.iterrows():
        nome = _sem_acento(jogador["player_name"])
        apelido = _sem_acento(_apelido_ou_none(jogador) or "")
        if busca in nome or busca in apelido:
            achados.append(jogador)

    if not achados:
        raise ValueError(f"Não encontrei nenhum jogador com '{texto}' nesta partida.")

    if len(achados) > 1:
        nomes = ", ".join(jogador["player_name"] for jogador in achados)
        raise ValueError(
            f"Encontrei mais de um jogador com '{texto}': {nomes}. "
            "Escreva um pouco mais do nome."
        )

    return achados[0]


def _relogio_em_segundos(relogio: str) -> int:
    """Converto um relógio do tipo '64:09' em segundos."""
    minutos, segundos = relogio.split(":")
    return int(minutos) * 60 + int(segundos)


def _fim_do_jogo_em_segundos(eventos) -> int:
    """Descubro quando o jogo acabou olhando o último evento (sem contar os pênaltis)."""
    jogo = eventos[eventos["period"] < PERIODO_DOS_PENALTIS]
    return int((jogo["minute"] * 60 + jogo["second"]).max())


def calcular_minutos_jogados(jogador, eventos) -> int:
    """Somo o tempo de cada posição em que o jogador esteve em campo.

    Quando a posição não tem hora de saída (None), ele ficou até o fim do jogo.
    """
    fim_do_jogo = _fim_do_jogo_em_segundos(eventos)

    segundos = 0
    for posicao in jogador["positions"]:
        inicio = _relogio_em_segundos(posicao["from"])
        fim = _relogio_em_segundos(posicao["to"]) if posicao["to"] else fim_do_jogo
        segundos += fim - inicio

    return round(segundos / 60)


def montar_perfil_do_jogador(eventos, escalacoes, texto_do_nome: str) -> dict:
    """Monto o perfil do jogador na partida: passes, finalizações, desarmes e minutos."""
    jogador = buscar_jogador(escalacoes, texto_do_nome)

    # A disputa de pênaltis fica de fora, senão as finalizações ficariam infladas
    jogo = eventos[eventos["period"] < PERIODO_DOS_PENALTIS]
    do_jogador = jogo[jogo["player_id"] == jogador["player_id"]]

    passes = do_jogador[do_jogador["type"] == "Pass"]
    finalizacoes = do_jogador[do_jogador["type"] == "Shot"]

    # Pass_outcome vazio quer dizer que o passe deu certo
    if "pass_outcome" in passes.columns:
        passes_certos = int(passes["pass_outcome"].isna().sum())
    else:
        passes_certos = len(passes)

    # Os desarmes são os duelos do tipo Tackle
    if "duel_type" in do_jogador.columns:
        desarmes = do_jogador[(do_jogador["type"] == "Duel") & (do_jogador["duel_type"] == "Tackle")]
    else:
        desarmes = do_jogador.iloc[0:0]

    return {
        "nome": jogador["player_name"],
        "apelido": _apelido_ou_none(jogador),
        "time": jogador["time"],
        "camisa": int(jogador["jersey_number"]),
        "minutos_jogados": calcular_minutos_jogados(jogador, eventos),
        "passes": len(passes),
        "passes_certos": passes_certos,
        "finalizacoes": len(finalizacoes),
        "gols": int((finalizacoes["shot_outcome"] == "Goal").sum()),
        "desarmes": len(desarmes),
    }