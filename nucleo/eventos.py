"""Identificação dos eventos principais de uma partida.

Etapa 3 do enunciado (parte de dados): antes de pedir o texto ao LLM, eu
separo aqui o que é importante no jogo, dividido em três fases: o tempo
regular, a prorrogação e a disputa de pênaltis (as duas últimas só quando
existiram).
"""

import pandas as pd

# Períodos do jogo nos dados: 1 e 2 são os tempos normais, 3 e 4 são a
# prorrogação e 5 é a disputa de pênaltis.
PERIODOS_TEMPO_REGULAR = (1, 2)
PERIODOS_PRORROGACAO = (3, 4)
PERIODO_DOS_PENALTIS = 5


def _nome_ou_none(valor):
    """O pandas usa NaN para campo vazio. Troco por None, que é mais fácil de tratar."""
    return None if pd.isna(valor) else valor


def listar_times(eventos) -> list[str]:
    """Devolvo os nomes dos dois times da partida."""
    return list(eventos["team"].dropna().unique())


def _buscar_assistente(eventos, finalizacao):
    """Procuro quem deu o último passe antes do gol. Se não houver, devolvo None."""
    id_passe = finalizacao.get("shot_key_pass_id")
    if id_passe is None or pd.isna(id_passe):
        return None

    passe = eventos[eventos["id"] == id_passe]
    if passe.empty:
        return None
    return _nome_ou_none(passe.iloc[0]["player"])


def listar_gols(eventos) -> list[dict]:
    """Devolvo os gols do jogo (tempo regular e prorrogação) em ordem de minuto.

    Os pênaltis cobrados durante o jogo entram aqui, marcados com penalti=True.
    A disputa de pênaltis fica de fora, porque ela é tratada à parte.
    """
    jogo = eventos[eventos["period"] < PERIODO_DOS_PENALTIS]
    times = listar_times(eventos)
    gols = []

    # Gols normais: finalizações com resultado Goal
    finalizacoes = jogo[(jogo["type"] == "Shot") & (jogo["shot_outcome"] == "Goal")]
    for _, evento in finalizacoes.iterrows():
        gols.append({
            "minuto": int(evento["minute"]),
            "periodo": int(evento["period"]),
            "time": evento["team"],
            "jogador": evento["player"],
            "assistencia": _buscar_assistente(eventos, evento),
            "penalti": evento.get("shot_type") == "Penalty",
            "origem": _nome_ou_none(evento.get("play_pattern")),
            "contra": False,
        })

    # Gol contra: o evento fica no time de quem errou, mas o gol vale para o adversário
    gols_contra = jogo[jogo["type"] == "Own Goal Against"]
    for _, evento in gols_contra.iterrows():
        adversarios = [time for time in times if time != evento["team"]]
        gols.append({
            "minuto": int(evento["minute"]),
            "periodo": int(evento["period"]),
            "time": adversarios[0] if adversarios else None,
            "jogador": evento["player"],
            "assistencia": None,
            "penalti": False,
            "origem": _nome_ou_none(evento.get("play_pattern")),
            "contra": True,
        })

    return sorted(gols, key=lambda gol: (gol["periodo"], gol["minuto"]))


def listar_cartoes(eventos) -> list[dict]:
    """Devolvo os cartões do jogo em ordem de minuto."""
    cartoes = []

    # O cartão pode vir de uma falta ou de uma conduta antidesportiva
    for coluna in ("foul_committed_card", "bad_behaviour_card"):
        if coluna not in eventos.columns:
            continue
        for _, evento in eventos[eventos[coluna].notna()].iterrows():
            cartoes.append({
                "minuto": int(evento["minute"]),
                "periodo": int(evento["period"]),
                "time": evento["team"],
                "jogador": evento["player"],
                "cartao": evento[coluna],
            })

    return sorted(cartoes, key=lambda cartao: (cartao["periodo"], cartao["minuto"]))


def _contar_gols(times, gols) -> dict:
    """Conto os gols de cada time e devolvo no formato {time: gols}."""
    placar = {time: 0 for time in times}
    for gol in gols:
        if gol["time"] in placar:
            placar[gol["time"]] += 1
    return placar


def _montar_fase(times, gols, cartoes, periodos) -> dict:
    """Separo os gols e os cartões de uma fase do jogo e calculo o placar dela.

    O placar da fase conta só os gols marcados naquela fase.
    """
    gols_da_fase = [gol for gol in gols if gol["periodo"] in periodos]
    cartoes_da_fase = [cartao for cartao in cartoes if cartao["periodo"] in periodos]
    return {
        "placar": _contar_gols(times, gols_da_fase),
        "gols": gols_da_fase,
        "cartoes": cartoes_da_fase,
    }


def listar_cobrancas_de_penaltis(eventos) -> list[dict]:
    """Devolvo as cobranças da disputa de pênaltis, na ordem em que aconteceram."""
    disputa = eventos[
        (eventos["period"] == PERIODO_DOS_PENALTIS) & (eventos["type"] == "Shot")
    ]
    if "index" in disputa.columns:
        disputa = disputa.sort_values("index")

    cobrancas = []
    for _, evento in disputa.iterrows():
        cobrancas.append({
            "time": evento["team"],
            "jogador": evento["player"],
            "resultado": evento["shot_outcome"],
        })
    return cobrancas


def _montar_fase_dos_penaltis(times, eventos):
    """Se teve disputa de pênaltis, devolvo o placar e as cobranças. Senão, None."""
    cobrancas = listar_cobrancas_de_penaltis(eventos)
    if not cobrancas:
        return None

    convertidas = [cobranca for cobranca in cobrancas if cobranca["resultado"] == "Goal"]
    return {
        "placar": _contar_gols(times, convertidas),
        "cobrancas": cobrancas,
    }


def _descobrir_vencedor(placar_do_jogo, penaltis):
    """Se teve pênaltis, quem decide é a disputa. Senão, são os gols do jogo.

    Se continuar empatado, devolvo None.
    """
    placar = penaltis["placar"] if penaltis else placar_do_jogo
    ranking = sorted(placar.items(), key=lambda item: item[1], reverse=True)
    if len(ranking) < 2 or ranking[0][1] == ranking[1][1]:
        return None
    return ranking[0][0]


def _numeros_do_placar(times, placar) -> str:
    """Escrevo só os números do placar, no formato '2 x 2'."""
    return f"{placar[times[0]]} x {placar[times[1]]}"


def _placar_com_nomes(times, placar) -> str:
    """Escrevo o placar com os nomes, no formato 'Time A 3 x 3 Time B'."""
    return f"{times[0]} {_numeros_do_placar(times, placar)} {times[1]}"


def _calcular_totais(tempo_regular, prorrogacao, penaltis, placar_do_jogo) -> dict:
    """Somo os gols de cada fase.

    Os pênaltis da disputa ficam separados: eles decidem quem vence, mas não
    contam como gols do jogo (o placar oficial da final de 2022, por exemplo,
    é 3 x 3, e não a soma com a disputa).
    """
    return {
        "gols_tempo_regular": sum(tempo_regular["placar"].values()),
        "gols_prorrogacao": sum(prorrogacao["placar"].values()) if prorrogacao else 0,
        "gols_do_jogo": sum(placar_do_jogo.values()),
        "penaltis_convertidos": sum(penaltis["placar"].values()) if penaltis else 0,
    }


def _montar_resumo_do_resultado(times, placar_do_jogo, tempo_regular, prorrogacao,
                                penaltis, vencedor) -> str:
    """Monto uma frase com o resultado, para ninguém ficar em dúvida de como o jogo terminou."""
    resumo = _placar_com_nomes(times, placar_do_jogo)

    if prorrogacao:
        numeros = _numeros_do_placar(times, tempo_regular["placar"])
        resumo += f" após a prorrogação ({numeros} no tempo regular)"

    if penaltis:
        resumo += f". Decidido nos pênaltis: {_placar_com_nomes(times, penaltis['placar'])}"
        if vencedor:
            resumo += f" ({vencedor} venceu)"

    return resumo + "."


def identificar_eventos_principais(eventos) -> dict:
    """Junto tudo em um só dicionário, que é o que as outras partes do projeto vão usar.

    As chaves prorrogacao e penaltis ficam None quando a fase não aconteceu.
    """
    times = listar_times(eventos)
    gols = listar_gols(eventos)
    cartoes = listar_cartoes(eventos)

    tempo_regular = _montar_fase(times, gols, cartoes, PERIODOS_TEMPO_REGULAR)

    prorrogacao = None
    if eventos["period"].isin(PERIODOS_PRORROGACAO).any():
        prorrogacao = _montar_fase(times, gols, cartoes, PERIODOS_PRORROGACAO)

    penaltis = _montar_fase_dos_penaltis(times, eventos)
    placar_do_jogo = _contar_gols(times, gols)
    vencedor = _descobrir_vencedor(placar_do_jogo, penaltis)

    return {
        "times": times,
        "resumo_do_resultado": _montar_resumo_do_resultado(
            times, placar_do_jogo, tempo_regular, prorrogacao, penaltis, vencedor
        ),
        "placar_do_jogo": placar_do_jogo,
        "vencedor": vencedor,
        "totais": _calcular_totais(tempo_regular, prorrogacao, penaltis, placar_do_jogo),
        "tempo_regular": tempo_regular,
        "prorrogacao": prorrogacao,
        "penaltis": penaltis,
    }