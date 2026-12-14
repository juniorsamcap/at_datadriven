"""Agente ReAct que responde perguntas sobre uma partida.

O agente decide sozinho qual ferramenta usar, lê o resultado e só então
responde. Se precisar, ele repete o ciclo com outra ferramenta. Os números
vêm sempre das ferramentas, então ele não precisa fazer conta nenhuma.
"""

from functools import lru_cache

from langchain.agents import create_agent
from langchain.messages import AIMessage, ToolMessage
from langchain_google_genai import ChatGoogleGenerativeAI

from nucleo.ferramentas import criar_ferramentas
from nucleo.llm import NOME_DO_MODELO, ErroDoLLM
from nucleo.partida import carregar_partida

# Limite de etapas por pergunta, para o agente não ficar em um ciclo sem fim.
LIMITE_DE_ETAPAS = 15

INSTRUCOES = """Você responde perguntas sobre uma partida de futebol usando somente as ferramentas disponíveis.

Como trabalhar:
1. Pense no que a pergunta pede e escolha a ferramenta certa.
2. Chame a ferramenta e leia o resultado. Se precisar de mais dados, chame outra.
3. Só responda depois de ter os números que as ferramentas devolveram.

Regras:
- Nunca invente números, jogadores, minutos ou resultados. Tudo o que você afirmar precisa vir de uma ferramenta.
- Cite os minutos exatamente como as ferramentas informam, como minuto da partida (por exemplo, um gol aos 54 minutos). Nunca converta para minutos do primeiro ou do segundo tempo.
- Se uma ferramenta devolver uma mensagem de erro (tipo, período, time ou jogador inválido), corrija os argumentos e tente de novo.
- Os gols da disputa de pênaltis não contam como gols do jogo.
- Nos dados, os times se chamam: {times}. Use exatamente esses nomes nas ferramentas, mas escreva os países em português na resposta (por exemplo, Brazil é Brasil).
- Quando houver empate na liderança, diga que houve empate e cite todos os líderes.
- Responda em português, de forma direta, em no máximo dois parágrafos curtos, sem emojis.
- Se a pergunta não for sobre esta partida, explique que você só consegue responder sobre ela."""


def _converter_erro(erro: Exception) -> ErroDoLLM:
    """Transforma o erro do Gemini em uma mensagem que o usuário entende."""
    texto = str(erro).lower()
    if "429" in texto or "quota" in texto or "resource_exhausted" in texto:
        return ErroDoLLM("Atingi o limite gratuito do Gemini. Espere um pouco e tente de novo.")
    if "401" in texto or "403" in texto or "api key" in texto or "permission" in texto:
        return ErroDoLLM("O Gemini recusou a chave. Confira o GOOGLE_API_KEY no arquivo .env.")
    return ErroDoLLM(f"O agente não conseguiu responder: {erro}")


@lru_cache(maxsize=4)
def criar_agente(id_partida: int):
    """Monta o agente de uma partida, com o Gemini e as ferramentas dela."""
    partida = carregar_partida(id_partida)
    times = sorted(partida["eventos"]["team"].dropna().unique())

    modelo = ChatGoogleGenerativeAI(model=NOME_DO_MODELO, max_retries=2)
    return create_agent(
        model=modelo,
        tools=criar_ferramentas(id_partida),
        system_prompt=INSTRUCOES.format(times=", ".join(times)),
    )


def perguntar_ao_agente(agente, pergunta: str, historico: list | None = None) -> dict:
    """Faz uma pergunta ao agente.

    O histórico é opcional: uma lista de mensagens anteriores no formato
    {"role": "user" ou "assistant", "content": "texto"}, para perguntas de
    acompanhamento. Devolve o texto da resposta e os passos que o agente deu.
    """
    mensagens = list(historico or []) + [{"role": "user", "content": pergunta}]

    try:
        resultado = agente.invoke(
            {"messages": mensagens},
            config={"recursion_limit": LIMITE_DE_ETAPAS},
        )
    except Exception as erro:
        raise _converter_erro(erro) from erro

    # Junto cada chamada de ferramenta com o resultado que ela devolveu.
    passos = []
    por_id = {}
    for mensagem in resultado["messages"]:
        if isinstance(mensagem, AIMessage):
            for chamada in mensagem.tool_calls:
                passo = {
                    "ferramenta": chamada["name"],
                    "argumentos": chamada["args"],
                    "resultado": "",
                }
                passos.append(passo)
                por_id[chamada["id"]] = passo
        elif isinstance(mensagem, ToolMessage):
            passo = por_id.get(mensagem.tool_call_id)
            if passo is not None:
                passo["resultado"] = str(mensagem.content)

    texto = resultado["messages"][-1].text.strip()
    if not texto:
        raise ErroDoLLM("O agente não devolveu nenhuma resposta. Tente perguntar de outro jeito.")

    return {"texto": texto, "passos": passos}