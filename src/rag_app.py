from langchain_openai import AzureChatOpenAI
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser
from dotenv import load_dotenv
import os

load_dotenv()

# Configuração do modelo Azure OpenAI
llm = AzureChatOpenAI(
    azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
    api_key=os.getenv("AZURE_OPENAI_API_KEY"),
    api_version=os.getenv("AZURE_OPENAI_API_VERSION"),
    deployment_name=os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME")
)

# Configuração de embeddings locais
embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")

# Carrega o vector store
vectorstore = Chroma(
    persist_directory="./chroma_db",
    embedding_function=embeddings
)

retriever = vectorstore.as_retriever()

# Template do prompt
template = """Baseado no contexto abaixo, escreva um parágrafo sobre características de pets:

Contexto: {context}

Resposta:"""

prompt = ChatPromptTemplate.from_template(template)

# Cria a chain RAG
chain = (
    {"context": retriever, "question": RunnablePassthrough()}
    | prompt
    | llm
    | StrOutputParser()
)

# Gera parágrafo sobre pets usando RAG
resposta = chain.invoke("Escreva um parágrafo sobre características de pets")
print(resposta)
