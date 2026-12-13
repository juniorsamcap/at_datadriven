"""Conversa com o Gemini.

Partes do LLM das etapas 3 e 6 do enunciado. Todo o resto do projeto chama
a função gerar_texto daqui, então se eu precisar trocar de modelo ou mexer
no tratamento de erros, só mudo este arquivo.
"""

import os
import time

from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI

# Leio a chave do arquivo .env, que fica fora do Git
load_dotenv()

NOME_DO_MODELO = "gemini-3.5-flash-lite"
TENTATIVAS = 2
ESPERA_ENTRE_TENTATIVAS = 3  # em segundos


class ErroDoLLM(Exception):
    """Erro ao gerar texto, com uma mensagem que já dá para mostrar à pessoa."""


def _traduzir_erro(erro) -> str:
    """Transformo o erro técnico da biblioteca em uma mensagem mais clara."""
    texto = str(erro).lower()

    if "429" in texto or "quota" in texto or "resource_exhausted" in texto:
        return "Atingi o limite gratuito do Gemini. Espere um pouco e tente de novo."
    if "401" in texto or "403" in texto or "permission" in texto or "api key" in texto:
        return "O Gemini recusou a chave. Confira a GOOGLE_API_KEY no arquivo .env."
    return f"Não consegui gerar o texto com o Gemini: {erro}"


def gerar_texto(instrucoes: str, pedido: str) -> str:
    """Mando as instruções (o papel do modelo) e o pedido (os fatos) e devolvo o texto."""
    if not os.getenv("GOOGLE_API_KEY"):
        raise ErroDoLLM("Não achei a GOOGLE_API_KEY. Confira o arquivo .env na raiz do projeto.")

    # As chaves {instrucoes} e {pedido} são preenchidas na hora. Assim, textos que
    # tenham chaves dentro (como dicionários) não confundem o modelo de prompt.
    prompt = ChatPromptTemplate.from_messages([
        ("system", "{instrucoes}"),
        ("human", "{pedido}"),
    ])
    cadeia = prompt | ChatGoogleGenerativeAI(model=NOME_DO_MODELO)

    ultimo_erro = None
    for tentativa in range(TENTATIVAS):
        try:
            resposta = cadeia.invoke({"instrucoes": instrucoes, "pedido": pedido})
        except Exception as erro:
            ultimo_erro = erro
        else:
            texto = resposta.text.strip()
            if texto:
                return texto
            ultimo_erro = ValueError("O Gemini devolveu uma resposta vazia.")

        if tentativa < TENTATIVAS - 1:
            time.sleep(ESPERA_ENTRE_TENTATIVAS)

    raise ErroDoLLM(_traduzir_erro(ultimo_erro)) from ultimo_erro