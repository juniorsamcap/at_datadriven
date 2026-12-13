"""Teste da camada que carrega a partida e guarda o resultado na memória."""

import time

from nucleo.partida import carregar_partida

ID_FINAL_1958 = 3888705

inicio = time.perf_counter()
partida = carregar_partida(ID_FINAL_1958)
primeira = time.perf_counter() - inicio

inicio = time.perf_counter()
de_novo = carregar_partida(ID_FINAL_1958)
segunda = time.perf_counter() - inicio

print(f"1ª chamada (busca na internet): {primeira:.2f} s")
print(f"2ª chamada (já estava na memória): {segunda:.4f} s")
print("É o mesmo objeto?", partida is de_novo)
print()
print("Resultado:", partida["principais"]["resumo_do_resultado"])
print("Gols na lista única:", len(partida["gols"]))
print("Cartões na lista única:", len(partida["cartoes"]))
print("Apelidos carregados:", len(partida["apelidos"]))
print("Primeiro gol:", partida["gols"][0])
print()

try:
    carregar_partida(-5)
except ValueError as erro:
    print("ID inválido deu erro, como esperado:", erro)