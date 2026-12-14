"""Teste do agente com perguntas da final de 1958. Cada pergunta chama o Gemini."""

from nucleo.agente import criar_agente, perguntar_ao_agente
from nucleo.llm import ErroDoLLM

ID_FINAL_1958 = 3888705

PERGUNTAS = [
    "Quem deu mais passes na partida?",
    "Qual jogador teve mais finalizações no primeiro tempo?",
    "Compare o Pelé e o Garrincha.",
    "Quem fez os gols do Brasil e quem deu as assistências?",
]

agente = criar_agente(ID_FINAL_1958)

for pergunta in PERGUNTAS:
    print("Pergunta:", pergunta)
    try:
        resposta = perguntar_ao_agente(agente, pergunta)
    except ErroDoLLM as erro:
        print("Erro:", erro)
        print()
        continue

    for passo in resposta["passos"]:
        print("  Ferramenta usada:", passo["ferramenta"], passo["argumentos"])
    print("Resposta:", resposta["texto"])
    print()