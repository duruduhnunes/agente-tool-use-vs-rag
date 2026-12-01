from dotenv import load_dotenv
load_dotenv()

import anthropic
import numpy as np
from chunks import carregar_chunks, modelo

client = anthropic.Anthropic()

documentos = carregar_chunks()
embeddings_docs = modelo.encode(documentos, normalize_embeddings=True)
print(f"{len(documentos)} chunks carregados.")

ferramentas = [
    {
        "name": "buscar_nos_projetos",
        "description": (
            "Busca trechos nos READMEs dos projetos de programação da Eduarda. "
            "Use quando a pergunta for sobre os projetos, tecnologias ou decisões dela. "
            "Cada trecho começa com 'Projeto > Seção'."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "consulta": {
                    "type": "string",
                    "description": "O que buscar, em poucas palavras.",
                }
            },
            "required": ["consulta"],
        },
    }
]

SISTEMA = (
    "Você responde perguntas sobre os projetos da Eduarda. "
    "Use a ferramenta de busca antes de responder sobre os projetos. "
    "Se os trechos não forem do projeto certo, busque de novo com outras palavras. "
    "Se mesmo assim não encontrar, diga que não encontrou essa informação. "
    "Responda em português, de forma curta."
)

def buscar_nos_projetos(consulta, k=4):
    embedding_consulta = modelo.encode([consulta], normalize_embeddings=True)[0]
    similaridades = embeddings_docs @ embedding_consulta
    melhores = np.argsort(-similaridades)[:k]
    print(f"  [busca: '{consulta}']")
    for i in melhores:
        print(f"     {similaridades[i]:.2f} | {documentos[i].splitlines()[0]}")
    return "\n\n---\n\n".join(documentos[i] for i in melhores)

MAX_RODADAS = 5

def responder(pergunta):
    mensagens = [{"role": "user", "content": pergunta}]
    for rodada in range(1, MAX_RODADAS + 1):
        resposta = client.messages.create(
            model="claude-sonnet-5-5",
            max_tokens=1000,
            system=SISTEMA,
            tools=ferramentas,
            messages=mensagens,
        )
        mensagens.append({"role": "assistant", "content": resposta.content})

        if resposta.stop_reason != "tool_use":
            break

        resultados = []
        for bloco in resposta.content:
            if bloco.type == "tool_use":
                resultado = buscar_nos_projetos(bloco.input["consulta"])
                resultados.append({
                    "type": "tool_result",
                    "tool_use_id": bloco.id,
                    "content": resultado,
                })
        mensagens.append({"role": "user", "content": resultados})

    texto = "".join(b.text for b in resposta.content if b.type == "text")
    return texto, rodada

if __name__ == "__main__":
    print("Agente iniciado. Digite 'sair' para encerrar.\n")

    while True:
        pergunta = input("Pergunta: ")
        if pergunta.strip().lower() == "sair":
            break
        texto, rodadas = responder(pergunta)
        print(f"\nClaude ({rodadas} rodadas): {texto}\n")