"""Interface em Streamlit para explorar uma partida de futebol.

Mostro o resultado, os eventos principais (gols e cartões) e o perfil de cada
jogador. Para rodar, na raiz do projeto:
    python -m streamlit run streamlit_app.py
"""

import pandas as pd
import streamlit as st

from nucleo.estatisticas import tabela_da_partida
from nucleo.eventos import PERIODOS_TEMPO_REGULAR
from nucleo.partida import carregar_partida

ID_PADRAO = 3888705

# A StatsBomb registra tudo em inglês, então traduzo só o que aparece nas tabelas.
ORIGENS_DO_GOL = {
    "Regular Play": "Jogada normal",
    "From Corner": "Escanteio",
    "From Free Kick": "Falta",
    "From Throw In": "Lateral",
    "From Counter": "Contra-ataque",
    "From Goal Kick": "Tiro de meta",
    "From Keeper": "Bola do goleiro",
    "From Kick Off": "Saída de bola",
}
NOMES_DOS_CARTOES = {
    "Yellow Card": "Amarelo",
    "Second Yellow": "Segundo amarelo",
    "Red Card": "Vermelho",
}

st.set_page_config(page_title="Análise de Partidas de Futebol", layout="wide")


def _fase(periodo: int) -> str:
    return "Tempo regular" if periodo in PERIODOS_TEMPO_REGULAR else "Prorrogação"


def montar_tabela_de_gols(gols: list, apelidos: dict) -> pd.DataFrame:
    linhas = []
    for gol in gols:
        linhas.append(
            {
                "Minuto": gol["minuto"],
                "Fase": _fase(gol["periodo"]),
                "Time": gol["time"],
                "Jogador": apelidos.get(gol["jogador"], gol["jogador"]),
                "Assistência": apelidos.get(gol["assistencia"], gol["assistencia"]) or "-",
                "Como saiu": ORIGENS_DO_GOL.get(gol["origem"], gol["origem"]),
                "Pênalti": "Sim" if gol["penalti"] else "Não",
                "Gol contra": "Sim" if gol["contra"] else "Não",
            }
        )
    return pd.DataFrame(linhas)


def montar_tabela_de_cartoes(cartoes: list, apelidos: dict) -> pd.DataFrame:
    linhas = []
    for cartao in cartoes:
        linhas.append(
            {
                "Minuto": cartao["minuto"],
                "Fase": _fase(cartao["periodo"]),
                "Time": cartao["time"],
                "Jogador": apelidos.get(cartao["jogador"], cartao["jogador"]),
                "Cartão": NOMES_DOS_CARTOES.get(cartao["cartao"], cartao["cartao"]),
            }
        )
    return pd.DataFrame(linhas)


# ---------- Barra lateral: escolha da partida ----------

st.title("Análise de Partidas de Futebol")
st.caption("Dados abertos da [StatsBomb](https://github.com/statsbomb/open-data).")

with st.sidebar:
    st.header("Partida")
    id_partida = st.number_input(
        "ID da partida (match_id)", min_value=1, value=ID_PADRAO, step=1
    )
    st.caption(
        "Exemplos: 3888705 (final de 1958, Brasil x Suécia) "
        "e 3869685 (final de 2022, Argentina x França)."
    )

# ---------- Carregamento dos dados ----------

try:
    with st.spinner("Buscando os dados da partida..."):
        partida = carregar_partida(int(id_partida))
        tabela = tabela_da_partida(int(id_partida))
except ValueError as erro:
    st.error(f"Não consegui carregar essa partida. {erro}")
    st.stop()

principais = partida["principais"]
totais = principais["totais"]
apelidos = partida["apelidos"]

# ---------- Resultado ----------

st.subheader(principais["resumo_do_resultado"])

coluna1, coluna2, coluna3, coluna4 = st.columns(4)
coluna1.metric("Gols no tempo regular", totais["gols_tempo_regular"])
coluna2.metric("Gols na prorrogação", totais["gols_prorrogacao"])
coluna3.metric("Gols do jogo", totais["gols_do_jogo"])
coluna4.metric("Pênaltis convertidos na disputa", totais["penaltis_convertidos"])

aba_eventos, aba_perfil = st.tabs(["Eventos principais", "Perfil do jogador"])

# ---------- Aba 1: eventos principais ----------

with aba_eventos:
    st.markdown("#### Gols")
    if partida["gols"]:
        st.dataframe(
            montar_tabela_de_gols(partida["gols"], apelidos),
            hide_index=True,
            width="stretch",
        )
    else:
        st.info("Não houve gols nesta partida.")

    st.markdown("#### Cartões")
    if partida["cartoes"]:
        st.dataframe(
            montar_tabela_de_cartoes(partida["cartoes"], apelidos),
            hide_index=True,
            width="stretch",
        )
    else:
        st.info("Não houve cartões nesta partida.")

# ---------- Aba 2: perfil do jogador ----------

with aba_perfil:
    if tabela.empty:
        st.info("Não encontrei jogadores para esta partida.")
    else:
        posicao = st.selectbox(
            "Jogador",
            options=list(tabela.index),
            format_func=lambda i: f"{tabela.loc[i, 'nome_curto']} ({tabela.loc[i, 'time']})",
        )
        jogador = tabela.loc[posicao]

        st.markdown(
            f"**{jogador['nome']}** · camisa {jogador['camisa']} · {jogador['time']}"
        )

        passes = int(jogador["passes"])
        certos = int(jogador["passes_certos"])
        aproveitamento = round(100 * certos / passes) if passes else 0

        c1, c2, c3, c4, c5 = st.columns(5)
        c1.metric("Minutos jogados", int(jogador["minutos_jogados"]))
        c2.metric("Passes", passes)
        c2.caption(f"{certos} certos ({aproveitamento}%)")
        c3.metric("Finalizações", int(jogador["finalizacoes"]))
        c4.metric("Gols", int(jogador["gols"]))
        c5.metric("Desarmes", int(jogador["desarmes"]))