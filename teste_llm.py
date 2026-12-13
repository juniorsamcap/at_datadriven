"""Teste manual da conexão com o Gemini (etapa 3 do enunciado, parte do LLM)."""

import os

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

# Leio a chave do arquivo .env, que fica fora do Git
load_dotenv()

if not os.getenv("GOOGLE_API_KEY"):
    raise SystemExit("Não achei a GOOGLE_API_KEY. Confira o arquivo .env na raiz do projeto.")

modelo = ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite")

try:
    resposta = modelo.invoke("Responda em uma frase curta: o que é um escanteio no futebol?")
except Exception as erro:
    raise SystemExit(f"Não consegui falar com o Gemini: {erro}")

print("Resposta do Gemini:")
print(resposta.text)