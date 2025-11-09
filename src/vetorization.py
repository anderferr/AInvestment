from langchain_text_splitters import CharacterTextSplitter
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.documents import Document

# Carrega o documento manualmente
with open("data/pets.txt", "r", encoding="utf-8") as f:
    text = f.read()

documents = [Document(page_content=text)]

# Divide o texto em chunks
text_splitter = CharacterTextSplitter(chunk_size=500, chunk_overlap=50)
docs = text_splitter.split_documents(documents)

# Configuração de embeddings locais
embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")

# Cria o vector store com ChromaDB
vectorstore = Chroma.from_documents(
    documents=docs,
    embedding=embeddings,
    persist_directory="./chroma_db"
)

print("Vetorização concluída!")
