# Agente com tool use sobre os meus projetos

Evolução do meu [assistente RAG](https://github.com/duruduhnunes/assistente-rag-portfolio-LLMs): em vez de o código sempre buscar 4 trechos e mandar para o Claude, aqui o **Claude recebe uma ferramenta de busca e decide sozinho** se busca, o que busca e se precisa buscar de novo.

Projeto de estudo em Python para aprender **tool use**, a base do que se chama de "agente de IA", e para medir, com uma avaliação de ponta a ponta, se vale a pena trocar o RAG pelo agente.

**Stack:** Python 3.13 · API do Claude (Anthropic) com tool use · sentence-transformers (embeddings locais) · NumPy

## Resultado

As mesmas 12 perguntas, com a mesma busca e o mesmo modelo. A única diferença é quem decide a busca.

| | Acertos | Chamadas à API |
|---|---|---|
| RAG (o código busca sempre, 1 vez) | 8/12 | 12 |
| Agente (o Claude decide as buscas) | **12/12** | 26 |

O agente acertou todas, mas fez cerca de 2,2 vezes mais chamadas. E cada chamada do agente também é maior, porque reenvia o histórico da conversa a cada rodada. A rodada completa de comparação, incluindo as chamadas do corretor, custou cerca de US$ 0,20.

## Como funciona o tool use

O Claude **não executa nada**. Ele só lê a descrição da ferramenta e, quando acha necessário, **pede** para usá-la. Quem executa é o meu código:

```
Rodada 1:  agente.py ──(pergunta + ferramentas)──> Claude
           Claude ──(pede buscar_nos_projetos("pacientes banco de dados"))──> agente.py
           agente.py executa a busca com embeddings

Rodada 2:  agente.py ──(histórico + resultado da busca)──> Claude
           Claude ──(resposta final)──> agente.py
```

Detalhes que o código trata:

- **O Claude não tem memória.** A cada rodada, o código reenvia a conversa inteira: a pergunta, o pedido de ferramenta e o resultado.
- **Cada pedido tem um id** (`tool_use_id`), e o resultado volta com o mesmo id. O Claude pode pedir **várias buscas na mesma rodada** (chamadas em paralelo), e o id liga cada resultado ao seu pedido.
- **`stop_reason`** diz se o Claude parou para pedir uma ferramenta (`tool_use`) ou se terminou (`end_turn`).
- **Limite de rodadas** (`MAX_RODADAS = 5`): uma trava de segurança para o agente não ficar buscando para sempre, já que cada rodada é uma chamada paga.

## Por que o agente acertou mais

| Pergunta | RAG | Agente |
|---|---|---|
| Qual o banco do projeto de filas? | a busca com a frase inteira trouxe outros projetos | buscou de novo com outras palavras (`queue fila banco`) e achou |
| Que banco o projeto de pacientes usa? | só vieram trechos de outro projeto com "pacientes" | reescreveu a consulta, um trecho certo entrou e ele leu o cabeçalho do projeto |
| Qual a acurácia do modelo do chatbot? | não recebeu o trecho com o número atual | fez uma segunda busca (`métricas acurácia resultado treino teste`) e achou o 93,9% |
| Qual o propósito do Saúde em Dados? | só recebeu trechos sobre o modelo de ML | fez uma busca extra e trouxe a introdução do projeto |

Ou seja: o agente **reescreve a consulta** em vez de buscar a frase inteira, **lê o resultado** e **tenta de novo** quando os trechos não são do projeto certo.

Nas duas perguntas sem resposta nos documentos ("já usou Kubernetes?" e "qual o nome da empresa?"), os dois sistemas responderam que não encontraram. O agente buscou mais de uma vez, mas **não inventou**.

## Avaliação de ponta a ponta (LLM como avaliador)

`comparar.py` roda as 12 perguntas nos dois sistemas e usa o Claude como **corretor**: ele recebe a pergunta, a resposta esperada (o gabarito que eu escrevi) e a resposta avaliada, e dá a nota.

- **A nota vem por uma ferramenta** (`registrar_nota`, com os campos `correta` e `motivo`). Assim a resposta sai num formato estruturado, sem precisar interpretar texto livre.
- **O modelo usado não aceitou `tool_choice` forçado** (erro 400: o tipo `"tool"` não é suportado para esse modelo). A solução foi pedir no prompt de sistema para usar sempre a ferramenta e tratar o caso em que ele não usa, contando como erro.
- **Regras de correção decididas antes de rodar:** vale com outras palavras; não vale inventar; "não encontrei" só vale quando a informação não existe nos documentos.
- **Revisão humana:** o script mostra o motivo de cada erro. Revisei as notas. Por exemplo, numa resposta do RAG que dizia "não encontrei", mas citava o Redis de passagem, concordei com o erro: a resposta precisava afirmar o banco com segurança.

Uma diferença interessante: na avaliação **só da busca** do projeto anterior, o RAG fazia 9/10. Na avaliação **das respostas**, fez 8/12. Achar um trecho do projeto certo não garante que a resposta saia certa.

## Como rodar

Pré-requisitos: Python 3 e uma chave da API da Anthropic.

```bash
git clone https://github.com/duruduhnunes/<repositorio>.git
cd <repositorio>
python3 -m venv .venv
source .venv/bin/activate
pip install torch --index-url https://download.pytorch.org/whl/cpu   # PyTorch só para CPU (bem menor)
pip install -r requirements.txt
```

Crie um arquivo `.env` na raiz com a sua chave (ele está no `.gitignore`):

```
ANTHROPIC_API_KEY=sua-chave-aqui
```

Comandos:

```bash
python agente.py       # agente interativo (digite "sair" para encerrar)
python comparar.py     # compara RAG e agente nas 12 perguntas (faz chamadas pagas)
python ferramenta.py   # primeiro passo: só mostra o Claude pedindo a ferramenta
python chunks.py       # lista os chunks dos documentos
```

## Estrutura

```
docs/           # READMEs dos meus projetos (a base de conhecimento)
chunks.py       # leitura dos .md, chunking e modelo de embeddings (do projeto RAG)
ferramenta.py   # passo 1: o Claude pede a ferramenta, sem executar nada
agente.py       # o agente: busca com embeddings + loop de rodadas
comparar.py     # RAG x agente, corrigidos por um LLM avaliador
```

## O que eu aprendi

- **Tool use é um vaivém:** o modelo pede, o código executa e devolve o resultado, e o modelo continua. É a mesma estrutura de qualquer agente; muda o número de ferramentas e de rodadas.
- **A descrição da ferramenta é um prompt.** É lendo esse texto que o Claude decide quando usar a ferramenta.
- **Agente não é de graça.** Acertou mais, mas com mais chamadas, e chamadas maiores. A escolha entre RAG e agente é uma troca entre qualidade, custo e tempo de resposta.
- **Avaliar a resposta é diferente de avaliar a busca.** E um LLM corretor também precisa de revisão humana.

## Limitações e próximos passos

- **Poucas perguntas e uma rodada só:** o LLM não responde sempre igual, então o placar pode variar. O próximo passo é rodar várias vezes e ter mais perguntas.
- **O corretor é o mesmo modelo que responde:** é uma prática comum, mas pode ter viés. Vale comparar com notas dadas por mim em algumas perguntas.
- **Medir tokens, não só chamadas:** a API informa os tokens de entrada e saída de cada chamada, o que daria o custo exato de cada sistema.
- **Mais ferramentas:** por exemplo, uma ferramenta para listar os projetos ou para ler um README inteiro.
