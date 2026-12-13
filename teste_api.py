"""Teste da API com o TestClient do FastAPI, sem precisar subir o servidor.

Por padrão eu não chamo o Gemini, para não gastar o limite do plano gratuito.
Para incluir o teste do /match_summary, rodo: python teste_api.py llm
"""

import sys

from fastapi.testclient import TestClient

from api.main import _encurtar, app

cliente = TestClient(app)
ID_FINAL_1958 = 3888705

print("1) Endpoints que aparecem na documentação")
caminhos = cliente.get("/openapi.json").json()["paths"]
print(list(caminhos))

print()
print("2) /player_profile com o Pelé")
resposta = cliente.post(
    "/player_profile", json={"match_id": ID_FINAL_1958, "jogador": "Pelé"}
)
print("Status:", resposta.status_code)
print(resposta.json())

print()
print("3) /player_profile com nome ambíguo ('an')")
resposta = cliente.post(
    "/player_profile", json={"match_id": ID_FINAL_1958, "jogador": "an"}
)
print("Status:", resposta.status_code)
detalhe = resposta.json()["detail"]
print("Tamanho da mensagem:", len(detalhe), "caracteres")
print(detalhe)
print("Teste direto do corte, com 1000 caracteres:", len(_encurtar("x" * 1000)))

print()
print("4) /player_profile com jogador que não existe")
resposta = cliente.post(
    "/player_profile", json={"match_id": ID_FINAL_1958, "jogador": "Zzzz"}
)
print("Status:", resposta.status_code)
print(resposta.json()["detail"])

print()
print("5) Partida que não existe e pedidos inválidos")
resposta = cliente.post("/player_profile", json={"match_id": 1, "jogador": "Pelé"})
print("ID inexistente -> status", resposta.status_code, "|", resposta.json()["detail"])
resposta = cliente.post("/match_summary", json={"match_id": -1})
print("ID negativo -> status", resposta.status_code, "|", resposta.json()["detail"][0]["msg"])
resposta = cliente.post("/player_profile", json={"match_id": ID_FINAL_1958, "jogador": "a"})
print("Jogador curto demais -> status", resposta.status_code, "|", resposta.json()["detail"][0]["msg"])

print()
if "llm" in sys.argv:
    print("6) /match_summary com o resumo da final de 1958 (chama o Gemini)")
    resposta = cliente.post("/match_summary", json={"match_id": ID_FINAL_1958})
    print("Status:", resposta.status_code)
    dados = resposta.json()
    print("Resultado:", dados["resultado"])
    print("Totais:", dados["totais"])
    print("Gols:", len(dados["gols"]), "| Cartões:", len(dados["cartoes"]))
    print("Texto:", dados["texto"])
else:
    print("6) Teste do /match_summary pulado. Para rodar com o Gemini: python teste_api.py llm")