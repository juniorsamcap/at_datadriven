"""Interface em Streamlit para explorar uma partida de futebol.

Mostro o resultado, os eventos principais com filtros, as estatísticas dos
jogadores em tabela e em gráfico, o perfil de cada jogador, a comparação entre
dois jogadores, o resumo e a narração da partida e um chat com o agente. Para
rodar, na raiz do projeto:
    python -m streamlit run streamlit_app.py
"""

from pathlib import Path

import pandas as pd
import streamlit as st

from nucleo.agente import criar_agente, perguntar_ao_agente
from nucleo.estatisticas import tabela_da_partida
from nucleo.eventos import PERIODOS_TEMPO_REGULAR
from nucleo.llm import ErroDoLLM
from nucleo.narracao import narrar_partida
from nucleo.partida import carregar_partida
from nucleo.resumo import gerar_resumo_da_partida

ID_PADRAO = 3888705
TODOS_OS_TIMES = "Os dois times"
OPCOES_DE_EVENTOS = ["Gols e cartões", "Só gols", "Só cartões"]
ESTILOS_DO_TEXTO = {
    "Resumo direto": "resumo",
    "Formal": "formal",
    "Humorístico": "humoristico",
    "Técnico": "tecnico",
}
# Para o agente não receber um histórico enorme, mando só as últimas mensagens.
MENSAGENS_DE_HISTORICO = 6

# Os termos de uso dos dados abertos pedem que a StatsBomb seja citada como
# fonte junto com o logo dela, então deixo o logo na barra lateral.
CAMINHO_DO_LOGO = Path(__file__).parent / "assets" / "hudl-statsbomb-logo-white.png"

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
    "Other": "Outra jogada",
}
NOMES_DOS_CARTOES = {
    "Yellow Card": "Amarelo",
    "Second Yellow": "Segundo amarelo",
    "Red Card": "Vermelho",
}

COLUNAS_DOS_GOLS = [
    "Minuto", "Fase", "Time", "Jogador", "Assistência", "Como saiu", "Pênalti", "Gol contra",
]
COLUNAS_DOS_CARTOES = ["Minuto", "Fase", "Time", "Jogador", "Cartão"]

ROTULOS_DA_TABELA = {
    "nome_curto": "Jogador",
    "nome": "Nome completo",
    "time": "Time",
    "camisa": "Camisa",
    "minutos_jogados": "Minutos",
    "passes": "Passes",
    "passes_certos": "Passes certos",
    "finalizacoes": "Finalizações",
    "gols": "Gols",
    "desarmes": "Desarmes",
}
ESTATISTICAS_DO_GRAFICO = [
    "Passes", "Passes certos", "Finalizações", "Gols", "Desarmes", "Minutos",
]

# Estatística que aparece na comparação e a coluna da tabela de onde ela vem.
ESTATISTICAS_DA_COMPARACAO = {
    "Passes": "passes",
    "Passes certos": "passes_certos",
    "Finalizações": "finalizacoes",
    "Gols": "gols",
    "Desarmes": "desarmes",
    "Minutos": "minutos_jogados",
}

st.set_page_config(page_title="Análise de Partidas de Futebol", layout="wide")


def _fase(periodo: int) -> str:
    return "Tempo regular" if periodo in PERIODOS_TEMPO_REGULAR else "Prorrogação"


def _como_saiu(gol: dict) -> str:
    """Gol de pênalti aparece como Pênalti, e os outros pela origem da jogada."""
    if gol["penalti"]:
        return "Pênalti"
    return ORIGENS_DO_GOL.get(gol["origem"], gol["origem"])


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
                "Como saiu": _como_saiu(gol),
                "Pênalti": "Sim" if gol["penalti"] else "Não",
                "Gol contra": "Sim" if gol["contra"] else "Não",
            }
        )
    return pd.DataFrame(linhas, columns=COLUNAS_DOS_GOLS)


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
    return pd.DataFrame(linhas, columns=COLUNAS_DOS_CARTOES)


def filtrar_por_time(dados: pd.DataFrame, coluna: str, time_escolhido: str) -> pd.DataFrame:
    """Devolve só as linhas do time escolhido, ou tudo quando são os dois times."""
    if time_escolhido == TODOS_OS_TIMES:
        return dados
    return dados[dados[coluna] == time_escolhido]


def rotulo_do_jogador(dados: pd.DataFrame, indice: int) -> str:
    """Texto que aparece nas caixas de escolha, por exemplo: Pelé (Brazil)."""
    return f"{dados.loc[indice, 'nome_curto']} ({dados.loc[indice, 'time']})"


def montar_comparacao(dados: pd.DataFrame, primeiro: int, segundo: int) -> pd.DataFrame:
    """Compara dois jogadores estatística por estatística."""
    nome1 = rotulo_do_jogador(dados, primeiro)
    nome2 = rotulo_do_jogador(dados, segundo)

    linhas = []
    for estatistica, coluna in ESTATISTICAS_DA_COMPARACAO.items():
        valor1 = int(dados.loc[primeiro, coluna])
        valor2 = int(dados.loc[segundo, coluna])
        if valor1 > valor2:
            lider = nome1
        elif valor2 > valor1:
            lider = nome2
        else:
            lider = "Empate"
        linhas.append(
            {"Estatística": estatistica, nome1: valor1, nome2: valor2, "Quem tem mais": lider}
        )
    return pd.DataFrame(linhas)


def mostrar_eventos(titulo: str, eventos: pd.DataFrame, time_escolhido: str, texto_vazio: str):
    st.markdown(f"#### {titulo}")
    eventos = filtrar_por_time(eventos, "Time", time_escolhido)
    if eventos.empty:
        st.info(texto_vazio)
    else:
        st.dataframe(eventos, hide_index=True, width="stretch")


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

# Quando troco de partida, começo de novo o texto gerado e a conversa com o agente.
if st.session_state.get("partida_da_sessao") != int(id_partida):
    st.session_state["partida_da_sessao"] = int(id_partida)
    st.session_state["texto_gerado"] = None
    st.session_state["conversa"] = []
conversa = st.session_state["conversa"]

# ---------- Barra lateral: filtro de time ----------

with st.sidebar:
    st.header("Filtros")
    time_escolhido = st.selectbox(
        "Time", [TODOS_OS_TIMES] + sorted(tabela["time"].unique())
    )

# ---------- Barra lateral: fonte dos dados ----------

with st.sidebar:
    st.divider()
    st.caption("Fonte dos dados")
    # Se o arquivo do logo não estiver na pasta assets, o app continua funcionando.
    if CAMINHO_DO_LOGO.exists():
        st.image(str(CAMINHO_DO_LOGO), width=200)
    st.caption(
        "Dados abertos da StatsBomb, usados aqui só para estudo. "
        "[Repositório dos dados](https://github.com/statsbomb/open-data)"
    )

tabela_filtrada = filtrar_por_time(tabela, "time", time_escolhido)

# ---------- Resultado ----------

st.subheader(principais["resumo_do_resultado"])

coluna1, coluna2, coluna3, coluna4 = st.columns(4)
coluna1.metric("Gols no tempo regular", totais["gols_tempo_regular"])
coluna2.metric("Gols na prorrogação", totais["gols_prorrogacao"])
coluna3.metric("Gols do jogo", totais["gols_do_jogo"])
coluna4.metric("Pênaltis convertidos na disputa", totais["penaltis_convertidos"])

aba_eventos, aba_estatisticas, aba_perfil, aba_comparacao, aba_texto, aba_agente = st.tabs(
    [
        "Eventos principais",
        "Estatísticas",
        "Perfil do jogador",
        "Comparar jogadores",
        "Resumo e narração",
        "Perguntar ao agente",
    ]
)

# ---------- Aba 1: eventos principais ----------

with aba_eventos:
    mostrar = st.radio("O que mostrar", OPCOES_DE_EVENTOS, horizontal=True)

    if mostrar in ("Gols e cartões", "Só gols"):
        mostrar_eventos(
            "Gols",
            montar_tabela_de_gols(partida["gols"], apelidos),
            time_escolhido,
            "Não houve gols com esse filtro.",
        )

    if mostrar in ("Gols e cartões", "Só cartões"):
        mostrar_eventos(
            "Cartões",
            montar_tabela_de_cartoes(partida["cartoes"], apelidos),
            time_escolhido,
            "Não houve cartões com esse filtro.",
        )

# ---------- Aba 2: estatísticas dos jogadores ----------

with aba_estatisticas:
    if tabela_filtrada.empty:
        st.info("Não encontrei jogadores para esse filtro.")
    else:
        tabela_exibida = tabela_filtrada.rename(columns=ROTULOS_DA_TABELA)

        st.markdown("#### Tabela de estatísticas")
        st.caption("Clique no título de uma coluna para ordenar.")
        st.dataframe(
            tabela_exibida.drop(columns=["Nome completo"]),
            hide_index=True,
            width="stretch",
        )

        st.markdown("#### Gráfico de barras")
        escolha1, escolha2 = st.columns(2)
        estatistica = escolha1.selectbox("Estatística", ESTATISTICAS_DO_GRAFICO)
        quantidade = escolha2.slider("Quantidade de jogadores", 3, 20, 10)

        maiores = tabela_exibida.nlargest(quantidade, estatistica)
        st.bar_chart(
            maiores,
            x="Jogador",
            y=estatistica,
            color="Time",
            horizontal=True,
            sort=f"-{estatistica}",
        )

# ---------- Aba 3: perfil do jogador ----------

with aba_perfil:
    if tabela_filtrada.empty:
        st.info("Não encontrei jogadores para esse filtro.")
    else:
        posicao = st.selectbox(
            "Jogador",
            options=list(tabela_filtrada.index),
            format_func=lambda i: rotulo_do_jogador(tabela_filtrada, i),
        )
        jogador = tabela_filtrada.loc[posicao]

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

# ---------- Aba 4: comparação entre dois jogadores ----------

with aba_comparacao:
    if len(tabela) in (0, 1):
        st.info("Preciso de pelo menos dois jogadores para comparar.")
    else:
        st.caption("A comparação usa todos os jogadores da partida, sem o filtro de time.")

        opcoes = list(tabela.index)
        escolha_a, escolha_b = st.columns(2)
        primeiro = escolha_a.selectbox(
            "Primeiro jogador",
            opcoes,
            format_func=lambda i: rotulo_do_jogador(tabela, i),
        )
        segundo = escolha_b.selectbox(
            "Segundo jogador",
            opcoes,
            index=1,
            format_func=lambda i: rotulo_do_jogador(tabela, i),
        )

        if primeiro == segundo:
            st.warning("Escolha dois jogadores diferentes para comparar.")
        else:
            comparacao = montar_comparacao(tabela, primeiro, segundo)
            nomes = [rotulo_do_jogador(tabela, primeiro), rotulo_do_jogador(tabela, segundo)]

            st.dataframe(comparacao, hide_index=True, width="stretch")

            por_estatistica = comparacao.set_index("Estatística")[nomes]
            grafico1, grafico2 = st.columns(2)
            with grafico1:
                st.markdown("#### Passes")
                st.bar_chart(
                    por_estatistica.loc[["Passes", "Passes certos"]], stack=False
                )
            with grafico2:
                st.markdown("#### Finalizações, gols e desarmes")
                st.bar_chart(
                    por_estatistica.loc[["Finalizações", "Gols", "Desarmes"]], stack=False
                )

# ---------- Aba 5: resumo e narração ----------

with aba_texto:
    st.caption(
        "O código calcula os fatos da partida e o Gemini só escreve o texto. "
        "Cada clique em Gerar texto usa uma chamada do plano gratuito."
    )
    nome_do_estilo = st.selectbox("Estilo do texto", list(ESTILOS_DO_TEXTO))

    if st.button("Gerar texto"):
        estilo = ESTILOS_DO_TEXTO[nome_do_estilo]
        try:
            with st.spinner("O Gemini está escrevendo..."):
                if estilo == "resumo":
                    texto = gerar_resumo_da_partida(principais, apelidos)
                else:
                    texto = narrar_partida(principais, apelidos, estilo)
            st.session_state["texto_gerado"] = {"estilo": nome_do_estilo, "texto": texto}
        except ErroDoLLM as erro:
            st.error(str(erro))

    gerado = st.session_state["texto_gerado"]
    if gerado:
        st.markdown(f"#### {gerado['estilo']}")
        st.write(gerado["texto"])

# ---------- Aba 6: perguntas ao agente ----------

with aba_agente:
    st.caption(
        "Pergunte sobre a partida, por exemplo: Quem deu mais passes na partida? "
        "Qual jogador teve mais finalizações no primeiro tempo? Compare o Pelé e o Garrincha."
    )

    area_da_conversa = st.container()

    with st.form("form_pergunta", clear_on_submit=True):
        pergunta = st.text_input("Sua pergunta")
        enviar = st.form_submit_button("Perguntar")

    if st.button("Limpar conversa"):
        conversa.clear()

    if enviar and pergunta.strip():
        historico = [
            {"role": mensagem["role"], "content": mensagem["content"]}
            for mensagem in conversa[-MENSAGENS_DE_HISTORICO:]
        ]
        try:
            with st.spinner("O agente está consultando os dados..."):
                agente = criar_agente(int(id_partida))
                resposta = perguntar_ao_agente(agente, pergunta.strip(), historico)
            conversa.append({"role": "user", "content": pergunta.strip()})
            conversa.append(
                {
                    "role": "assistant",
                    "content": resposta["texto"],
                    "passos": resposta["passos"],
                }
            )
        except ErroDoLLM as erro:
            st.error(str(erro))

    with area_da_conversa:
        for mensagem in conversa:
            with st.chat_message(mensagem["role"]):
                st.write(mensagem["content"])
                if mensagem.get("passos"):
                    with st.expander("Ver como o agente chegou a essa resposta"):
                        for passo in mensagem["passos"]:
                            st.markdown(f"**Ferramenta usada:** `{passo['ferramenta']}`")
                            st.json(passo["argumentos"])
                            st.code(passo["resultado"], language=None)