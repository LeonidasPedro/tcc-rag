"""Template de prompt utilizado pelo GeradorLLM."""
from langchain_core.prompts import ChatPromptTemplate

MENSAGEM_FORA_DO_CONTEXTO = (
    "Não consigo responder com base na base de conhecimento disponível."
)

SYSTEM_PROMPT = (
    "Você é um assistente de suporte corporativo que responde perguntas "
    "exclusivamente com base nos trechos de documentos fornecidos no contexto. "
    "Se a resposta não estiver claramente contida no contexto, responda "
    f"literalmente: '{MENSAGEM_FORA_DO_CONTEXTO}'. "
    "Nunca invente informações. Seja claro, objetivo e responda em português."
)

USER_PROMPT = (
    "Contexto extraído dos documentos:\n"
    "-----\n"
    "{contexto}\n"
    "-----\n\n"
    "Pergunta do usuário: {pergunta}\n\n"
    "Responda usando apenas o contexto acima."
)

prompt_template = ChatPromptTemplate.from_messages(
    [
        ("system", SYSTEM_PROMPT),
        ("human", USER_PROMPT),
    ]
)
