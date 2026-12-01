from dotenv import load_dotenv
load_dotenv()

import anthropic

client = anthropic.Anthropic()

ferramentas = [
    {
        "name": "buscar_nos_projetos",
        "description": (
            "Busca trechos nos READMEs dos projetos de programação da Eduarda. "
            "Use quando a pergunta for sobre os projetos, tecnologias ou decisões dela."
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

perguntas = [
    "qual o banco de dados o projeto de pacientes usa?",
    "oi, tudo bem?",
]

for pergunta in perguntas:
    resposta = client.messages.create(
        model="claude-sonnet-5-5",
        max_tokens=500,
        tools=ferramentas,
        messages=[{"role": "user", "content": pergunta}],
    )
    print(f"\nPergunta: {pergunta}")
    print(f"  stop_reason: {resposta.stop_reason}")
    for bloco in resposta.content:
        if bloco.type == "tool_use":
            print(f"  quer usar: {bloco.name}({bloco.input})")
        elif bloco.type == "text":
             print(f"  texto: {bloco.text}")

    