"""Vetorização unificada: Notícias (Google) + Preços de Ações (B3) -> ChromaDB"""

import sqlite3
import shutil
from pathlib import Path

from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.documents import Document


def limpar_vectorstore(persist_dir="./chroma_db_unified"):
    """Remove vectorstore existente para começar do zero"""
    path = Path(persist_dir)
    if path.exists():
        shutil.rmtree(path)
        print(f"🗑️ Vectorstore anterior removido: {persist_dir}")


def carregar_noticias(db_path="../data/market_data.db"):
    """Carrega notícias do Google News"""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT id, termo, categoria, titulo, descricao, data_noticia, mes_inicio, mes_fim
        FROM search
        ORDER BY data_coleta DESC
    """)
    
    documents = []
    for row in cursor.fetchall():
        noticia_id, termo, categoria, titulo, descricao, data_noticia, mes_inicio, mes_fim = row
        
        content = f"Notícia: {titulo}\n{descricao}" if descricao else f"Notícia: {titulo}"
        
        metadata = {
            "source": "google_news",
            "id": noticia_id,
            "termo": termo,
            "categoria": categoria,
            "data": data_noticia,
            "mes_inicio": mes_inicio,
            "mes_fim": mes_fim
        }
        
        documents.append(Document(page_content=content, metadata=metadata))
    
    conn.close()
    return documents


def carregar_acoes(db_path="../data/stock_prices.db"):
    """Carrega dados de ações da B3"""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT ticker, date, open, high, low, close, volume
        FROM stock_prices
        ORDER BY date DESC
    """)
    
    documents = []
    for row in cursor.fetchall():
        ticker, date, open_price, high, low, close, volume = row
        
        # Calcular variação diária
        variacao = ((close - open_price) / open_price * 100) if open_price else 0
        
        content = (
            f"Ação: {ticker}\n"
            f"Data: {date}\n"
            f"Abertura: R$ {open_price:.2f}\n"
            f"Máxima: R$ {high:.2f}\n"
            f"Mínima: R$ {low:.2f}\n"
            f"Fechamento: R$ {close:.2f}\n"
            f"Volume: {volume:,}\n"
            f"Variação: {variacao:+.2f}%"
        )
        
        metadata = {
            "source": "b3_stocks",
            "ticker": ticker,
            "data": date,
            "close": close,
            "volume": volume,
            "variacao": round(variacao, 2)
        }
        
        documents.append(Document(page_content=content, metadata=metadata))
    
    conn.close()
    return documents


def vetorizar_documentos(documents, persist_dir="./chroma_db_unified"):
    """Vetoriza documentos e salva no ChromaDB"""
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=50,
        separators=["\n\n", "\n", ". ", " "]
    )
    docs = text_splitter.split_documents(documents)
    
    embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
    
    vectorstore = Chroma.from_documents(
        documents=docs,
        embedding=embeddings,
        persist_directory=persist_dir
    )
    
    return vectorstore, len(docs)


if __name__ == "__main__":
    PERSIST_DIR = "./chroma_db_unified"
    
    print("="*60)
    print("� VETORIZAÇÃO UNIFICADA - NOTÍCIAS + AÇÕES")
    print("="*60)
    
    # Limpar vectorstore anterior
    limpar_vectorstore(PERSIST_DIR)
    
    # Carregar notícias
    print("\n📰 Carregando notícias do Google...")
    docs_noticias = carregar_noticias()
    print(f"✅ {len(docs_noticias)} notícias carregadas")
    
    # Carregar ações
    print("\n📊 Carregando dados de ações da B3...")
    docs_acoes = carregar_acoes()
    print(f"✅ {len(docs_acoes)} registros de ações carregados")
    
    # Combinar todos os documentos
    todos_documentos = docs_noticias + docs_acoes
    print(f"\n📦 Total de documentos: {len(todos_documentos)}")
    
    # Vetorizar
    print(f"\n🔄 Vetorizando em {PERSIST_DIR}...")
    vectorstore, total_chunks = vetorizar_documentos(todos_documentos, PERSIST_DIR)
    
    print("\n" + "="*60)
    print("✅ VETORIZAÇÃO CONCLUÍDA!")
    print("="*60)
    print(f"📊 Estatísticas:")
    print(f"   • Notícias: {len(docs_noticias)}")
    print(f"   • Ações: {len(docs_acoes)}")
    print(f"   • Total documentos: {len(todos_documentos)}")
    print(f"   • Total chunks: {total_chunks}")
    print(f"   • Vectorstore: {PERSIST_DIR}")
    print("="*60)

