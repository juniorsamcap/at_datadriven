# Análise de partidas de futebol com Python

## 1. Sobre o projeto

Este projeto é o meu Assessment da disciplina de Data-Driven Apps com Python (por isso o nome `at_datadriven`). Ele analisa partidas de futebol usando os dados abertos da StatsBomb. A partir do número de uma partida, o projeto mostra o resultado, os gols e os cartões, monta o perfil de cada jogador, escreve um resumo e uma narração da partida em três estilos e ainda responde perguntas feitas em linguagem natural.

Fiz duas versões que cobrem as mesmas funcionalidades e rodam cada uma sozinha, sem precisar da outra ligada:

- **Versão FastAPI + LLM:** uma API com os endpoints `/match_summary` e `/player_profile`, com entrada e saída validadas pelo Pydantic.
- **Versão Streamlit + LangChain:** uma interface com tabelas, filtros, gráficos, comparação entre jogadores e um agente ReAct que responde perguntas sobre a partida.

As duas usam a pasta `nucleo`, que guarda o código compartilhado (busca dos dados, contas, ferramentas e textos).

A ideia central que segui: **o código calcula os fatos e o LLM só escreve o texto**. Placar, gols, assistências e estatísticas vêm de contas feitas em Python. O Gemini recebe esses fatos já prontos e só os transforma em texto. Fiz assim porque, nos testes, o LLM errava contas quando eu pedia para ele contar sozinho.

## 2. Objetivo

Praticar a construção de uma aplicação orientada a dados do começo ao fim: buscar dados reais, tratar e validar, expor por uma API, integrar um LLM com cuidado, criar uma interface interativa e montar um agente que usa ferramentas para consultar os dados.

## 3. Fonte dos dados

Os dados são da [StatsBomb Open Data](https://github.com/statsbomb/open-data), lidos com a biblioteca `statsbombpy`. Cito a fonte aqui e na interface, junto com o logo da StatsBomb, como os termos de uso dos dados abertos pedem. O arquivo do logo está na pasta `assets` e foi baixado do [Media Pack oficial](https://statsbomb.com/media-pack/). O logo pertence à StatsBomb e está no projeto só para dar o crédito da fonte. Só uso dados abertos e públicos, de partidas de campeonatos que a StatsBomb liberou.

Partidas que usei nos testes:

- Final da Copa de 1958, Brasil 5 x 2 Suécia: `match_id` **3888705** (é a partida dos exemplos deste README).
- Final da Copa de 2022, Argentina 3 x 3 França, decidida nos pênaltis: `match_id` **3869685** (serve para testar prorrogação e pênaltis).

## 4. Estrutura do repositório

```text
at_datadriven/
├── api/                    Versão FastAPI
│   ├── main.py             Endpoints /match_summary e /player_profile
│   └── schemas.py          Modelos do Pydantic (entrada e saída)
├── assets/                 Imagens usadas na interface
│   └── hudl-statsbomb-logo-white.png   Logo da StatsBomb
├── nucleo/                 Código compartilhado pelas duas versões
│   ├── dados.py            Busca eventos e escalações na StatsBomb
│   ├── eventos.py          Gols, cartões e resultado, separados por fase
│   ├── perfil.py           Perfil de um jogador
│   ├── estatisticas.py     Tabela com as estatísticas de todos os jogadores
│   ├── partida.py          Carrega a partida e guarda na memória
│   ├── llm.py              Conexão com o Gemini e tratamento de erros
│   ├── resumo.py           Resumo da partida
│   ├── narracao.py         Narração em três estilos
│   ├── ferramentas.py      Ferramentas que o agente usa
│   └── agente.py           Agente ReAct
├── streamlit_app.py        Versão Streamlit
├── teste_*.py              Scripts de teste de cada parte
├── requirements.txt        Dependências com as versões fixadas
├── .env.example            Modelo do arquivo com a chave do Gemini
└── README.md
```

## 5. Como configurar o ambiente

Desenvolvi no Windows, com Python 3.14.6 e VS Code. As versões do `requirements.txt` são recentes, então só testei com essa versão do Python.

1. Clone o repositório e entre na pasta:

```powershell
git clone https://github.com/juniorsamcap/at_datadriven.git
cd at_datadriven
```

2. Crie e ative o ambiente virtual:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

3. Instale as dependências:

```powershell
python -m pip install -r requirements.txt
```

4. Crie o arquivo `.env` a partir do modelo:

```powershell
Copy-Item .env.example .env
```

Depois abra o `.env` e troque `cole_sua_chave_aqui` pela sua chave do Gemini. Eu uso o plano gratuito, com uma chave criada no Google AI Studio (https://aistudio.google.com/apikey), numa conta Google pessoal. O `.env` está no `.gitignore` e nunca sobe para o GitHub.

O plano gratuito tem limite de chamadas. Se aparecer um aviso de limite, é só esperar um pouco e tentar de novo. As partes que não usam o Gemini (dados, estatísticas, tabelas, gráficos e comparação) funcionam sem chave.

## 6. Como executar

Sempre na raiz do projeto, com o ambiente virtual ativo.

**API (FastAPI):**

```powershell
python -m uvicorn api.main:app --reload
```

A documentação interativa fica em http://127.0.0.1:8000/docs. Lá dá para testar os endpoints direto pelo navegador, com o botão Try it out.

**Interface (Streamlit):**

```powershell
python -m streamlit run streamlit_app.py
```

A página abre em http://localhost:8501. Na barra lateral escolho o ID da partida e o filtro de time. As abas são: Eventos principais, Estatísticas, Perfil do jogador, Comparar jogadores, Resumo e narração e Perguntar ao agente.

**Testes:** cada parte tem um script que mostra o resultado no terminal, por exemplo:

```powershell
python teste_perfil.py
python teste_ferramentas.py
```

Os que chamam o Gemini são `teste_llm.py`, `teste_resumo.py`, `teste_narracao.py` e `teste_agente.py`. O `teste_api.py` só chama o Gemini se eu rodar com o argumento `llm`.

## 7. Exemplos de entrada e saída

Todos os exemplos usam a final de 1958 (`match_id` 3888705).

### 7.1 Perfil de um jogador: POST /player_profile

Entrada:

```json
{
  "match_id": 3888705,
  "jogador": "Pelé"
}
```

Saída:

```json
{
  "match_id": 3888705,
  "nome": "Édson Arantes do Nascimento",
  "apelido": "Pelé",
  "time": "Brazil",
  "camisa": 10,
  "minutos_jogados": 91,
  "passes": 51,
  "passes_certos": 39,
  "finalizacoes": 7,
  "gols": 2,
  "desarmes": 1
}
```

A busca aceita nome ou apelido, sem acento e sem diferenciar maiúsculas. Se o texto não achar ninguém, ou achar mais de um jogador, a API responde com erro 400 e uma mensagem explicando. Por exemplo, para o jogador `Zzzz`:

```json
{"detail": "Não encontrei nenhum jogador com 'Zzzz' nesta partida."}
```

Se o `match_id` for inválido, o Pydantic recusa com erro 422 (por exemplo, `Input should be greater than 0` para um número negativo).

### 7.2 Resumo e narração da partida: POST /match_summary

Entrada (o campo `estilo` aceita `resumo`, `formal`, `humoristico` e `tecnico`):

```json
{
  "match_id": 3888705,
  "estilo": "humoristico"
}
```

Saída, abreviada (a lista de gols original tem 7 itens e o texto completo é maior):

```json
{
  "match_id": 3888705,
  "estilo": "humoristico",
  "resultado": "Brazil 5 x 2 Sweden.",
  "vencedor": "Brazil",
  "totais": {
    "gols_tempo_regular": 7,
    "gols_prorrogacao": 0,
    "gols_do_jogo": 7,
    "penaltis_convertidos": 0
  },
  "gols": [
    {
      "minuto": 4,
      "periodo": 1,
      "time": "Sweden",
      "jogador": "Nils Liedholm",
      "assistencia": "Agne Simonsson",
      "penalti": false,
      "origem": "Regular Play",
      "contra": false
    }
  ],
  "cartoes": [],
  "texto": "Rapaz, teve chuva de bola na rede e sete gols para ninguém botar defeito. ..."
}
```

Os campos `resultado`, `totais`, `gols` e `cartoes` vêm do código. Só o campo `texto` é escrito pelo Gemini, e ele muda a cada chamada.

Se o limite gratuito do Gemini acabar, ou a chave for recusada, a API responde com erro 503 e uma mensagem clara.

### 7.3 Partida com prorrogação e pênaltis (final de 2022)

Essa partida é a que mais mostra o cuidado que tive com o placar. O resultado é montado pelo código, e a disputa de pênaltis não é somada aos gols do jogo:

```json
{
  "resultado": "Argentina 3 x 3 France após a prorrogação (2 x 2 no tempo regular). Decidido nos pênaltis: Argentina 4 x 2 France (Argentina venceu).",
  "totais": {
    "gols_tempo_regular": 4,
    "gols_prorrogacao": 2,
    "gols_do_jogo": 6,
    "penaltis_convertidos": 6
  }
}
```

### 7.4 Perguntas ao agente (aba Perguntar ao agente, no Streamlit)

O agente segue o ciclo ReAct: ele pensa no que a pergunta pede, escolhe uma ferramenta, lê o resultado e só então responde. Cada resposta traz uma seção que mostra qual ferramenta foi usada, com quais argumentos, e o que ela devolveu.

As três ferramentas são:

- `resultado_e_gols_da_partida`: resultado, gols, assistências e cartões.
- `contar_eventos`: consulta de eventos específicos (passes, finalizações, gols, desarmes, faltas, interceptações e cartões), com filtro de período, time e jogador.
- `comparar_jogadores`: comparação direta entre dois jogadores.

Exemplos reais:

| Pergunta | Ferramenta e argumentos | Resposta |
| --- | --- | --- |
| Quem deu mais passes na partida? | `contar_eventos` com `tipo: passes` | O jogador que deu mais passes na partida foi Gunnar Gren, da Suécia, com um total de 71 passes. |
| Qual jogador teve mais finalizações no primeiro tempo? | `contar_eventos` com `tipo: finalizacoes` e `periodo: primeiro_tempo` | O jogador que teve mais finalizações no primeiro tempo foi Vavá, do Brasil, com 6 finalizações. |
| Compare o Pelé e o Garrincha. | `comparar_jogadores` | Pelé levou vantagem em passes (51 a 38), finalizações (7 a 4) e gols (2 a 0), e os dois empataram em minutos e desarmes. |

## 8. Decisões e limitações

- **Prorrogação e pênaltis:** a análise separa tempo regular, prorrogação e disputa de pênaltis. Os gols da disputa não entram nos gols do jogo nem nas finalizações dos jogadores. O pênalti cobrado durante o jogo conta como gol normal.
- **Minutos:** seguem o registro da StatsBomb, que pode diferir em um minuto do que aparece nas súmulas. O pênalti do Messi na final de 2022, por exemplo, aparece no minuto 22.
- **Nomes:** os dados trazem o nome completo (o Pelé é "Édson Arantes do Nascimento"). Uso o apelido da escalação para mostrar e para buscar.
- **Textos do LLM:** mudam a cada chamada. Os números vêm sempre do código, e as regras do prompt proíbem o Gemini de inventar fatos, mas é sempre bom conferir o texto com as tabelas.
- **Plano gratuito:** o Gemini tem limite de chamadas. Para economizar, os textos só são gerados quando clico nos botões.
- **Dados:** só funcionam partidas que existem nos dados abertos da StatsBomb.