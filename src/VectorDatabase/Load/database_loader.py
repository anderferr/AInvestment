"""
Carregamento de dados no banco SQLite.
"""

import sqlite3


class DatabaseLoader:
    """Gerencia conexão e inserção de dados no SQLite."""
    
    def __init__(self, db_path="../../data/market_data.db"):
        """
        Args:
            db_path: Caminho para arquivo SQLite
        """
        self.db_path = db_path
        self.conn = None
        self.cursor = None
    
    def conectar(self):
        """Estabelece conexão com banco."""
        self.conn = sqlite3.connect(self.db_path)
        self.cursor = self.conn.cursor()
    
    def criar_tabela(self):
        """Cria tabela search se não existir."""
        self.cursor.execute("""
        CREATE TABLE IF NOT EXISTS search (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            termo TEXT,
            categoria TEXT,
            mes_inicio TEXT,
            mes_fim TEXT,
            titulo TEXT,
            descricao TEXT,
            data_noticia TEXT,
            data_coleta TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)
        self.conn.commit()
    
    def inserir_noticias(self, dados):
        """
        Insere lista de notícias no banco.
        
        Args:
            dados: Lista de tuplas (termo, categoria, mes_inicio, mes_fim, titulo, descricao, data_noticia)
        
        Returns:
            Número de registros inseridos
        """
        if not dados:
            return 0
        
        self.cursor.executemany("""
            INSERT INTO search (termo, categoria, mes_inicio, mes_fim, titulo, descricao, data_noticia)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, dados)
        self.conn.commit()
        
        return len(dados)
    
    def fechar(self):
        """Fecha conexão com banco."""
        if self.conn:
            self.conn.close()
    
    def __enter__(self):
        """Context manager: entrada."""
        self.conectar()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager: saída."""
        self.fechar()
