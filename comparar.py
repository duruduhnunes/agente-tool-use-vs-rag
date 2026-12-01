from agente import client, buscar_nos_projetos, responder

MODELO = "claude-sonnet-5-5"

SISTEMA_RAG = (
    "Você responde perguntas sobre os projetos e a experiência da Eduarda. "
    "Use APENAS o contexto fornecido. Cada trecho começa com 'Projeto > Seção'. "
    "Se a resposta não estiver no contexto, diga que não encontrou essa informação. "
    "Responda em português, de forma curta."
)

def responder_rag(pergunta):
    contexto = buscar_nos_projetos(pergunta)
    prompt = f"Contexto:\n{contexto}\n\nPergunta: {pergunta}"
    resposta = client.messages.create(
        model=MODELO,
        max_tokens=500,
        system=SISTEMA_RAG,
        messages=[{"role": "user", "content": prompt}],
    )
    texto = "".join(b.text for b in resposta.content if b.type == "text")
    return texto, 1

FERRAMENTA_NOTA = {
    "name": "registrar_nota",
    "description": "Registra se a resposta avaliada está correta.",
    "input_schema": {
        "type": "object",
        "properties": {
            "correta": {
                "type": "boolean",
                "description": "true se a resposta avaliada está correta.",
            },
            "motivo": {
                "type": "string",
                "description": "Explicação curta da nota.",
            },
        },
        "required": ["correta", "motivo"],
    },
}

SISTEMA_CORRETOR = (
    "Você é um corretor. Compare a resposta avaliada com a resposta esperada. "
    "Considere correta se ela tiver a informação principal da esperada, "
    "mesmo com outras palavras ou com informações extras corretas. "
    "Considere errada se faltar a informação principal, se contradizer a esperada "
    "ou se inventar algo. Quando a esperada disser que não há a informação, "
    "a resposta só é correta se disser que não encontrou, sem inventar."
    "Registre a nota SEMPRE usando a ferramenta registrar_nota."
)

def julgar(pergunta, esperada, resposta):
    conteudo = (
        f"Pergunta: {pergunta}\n\n"
        f"Resposta esperada: {esperada}\n\n"
        f"Resposta avaliada: {resposta}"
    )
    resultado = client.messages.create(
        model=MODELO,
        max_tokens=1000,
        system=SISTEMA_CORRETOR,
        tools=[FERRAMENTA_NOTA],
        messages=[{"role": "user", "content": conteudo}],
    )
    for bloco in resultado.content:
        if bloco.type == "tool_use":
            return bloco.input["correta"], bloco.input["motivo"]
    print("     AVISO: o corretor não usou a ferramenta.")
    return False, "o corretor não registrou a nota"


SEM_RESPOSTA = "Não há essa informação: o correto é dizer que não encontrou."

CASOS = [
    ("com qual proposito voce criou o sistema de saude em dados utilizando machine learning?",
     "Um chatbot para gestores municipais de saúde que transforma pedidos em linguagem natural "
     "(ex.: 'quero o relatório das gestantes de julho') em relatórios. O modelo de ML só "
     "classifica a intenção; o backend executa consultas já escritas."),
    ("qual modelo de machine learning voce escolheu?",
     "TF-IDF com pedaços de palavras + Regressão Logística (scikit-learn)."),
    ("no projeto de filas, qual lib voce usou para gerenciar as filas?",
     "BullMQ."),
    ("qual o banco voce usou pra o projeto de filas?",
     "Redis."),
    ("no PACIENTES API voce usou qual ORM ?",
     "Mongoose, que tecnicamente é um ODM (com MongoDB)."),
    ("no rocket fastify, voce usou qual ORM?",
     "Drizzle ORM."),
    ("como funciona a dead letter queue?",
     "Depois de falhar nas 3 tentativas, o job é copiado para a fila notifications-dlq, "
     "com os dados e o motivo da falha, para investigar e reenviar."),
    ("qual a regra de risco para hipertensos?",
     "Pela última pressão: baixo abaixo de 140/90; moderado 140–159 ou 90–99; "
     "alto ≥ 160 ou ≥ 100."),
    ("que banco de dados o projeto de pacientes usa?",
     "MongoDB."),
    ("qual a acuracia do modelo do chatbot?",
     "93,9% na validação cruzada. A resposta 93,7% NÃO conta como correta."),
    ("a Eduarda já usou Kubernetes em algum projeto?",
     SEM_RESPOSTA),
    ("qual o nome da empresa onde a Eduarda trabalha?",
     SEM_RESPOSTA),
]

sistemas = {"RAG": responder_rag, "Agente": responder}
placar = {"RAG": [0, 0], "Agente": [0, 0]}

for pergunta, esperada in CASOS:
    print(f"\n=== {pergunta}")
    for nome, funcao in sistemas.items():
        resposta, chamadas = funcao(pergunta)
        correta, motivo = julgar(pergunta, esperada, resposta)
        if correta:
            placar[nome][0] += 1
        placar[nome][1] += chamadas 
        marca = "OK " if correta else "ERRO"
        print(f"  >> {nome:6} {marca} ({chamadas} chamada(s))")
        if not correta:
            print(f"     motivo: {motivo}")

print("\n========== RESULTADO ==========")
for nome, (acertos, chamadas) in placar.items():
    print(f"{nome:6} {acertos}/{len(CASOS)} acertos | {chamadas} chamadas à API")
