"""
Módulo Load: Persistência de dados em banco SQLite.
Responsável por criar tabelas e inserir dados no banco.
"""

import sqlite3
from typing import List, Dict, Optional
from pathlib import Path
import logging


class DatabaseLoader:
    """Gerencia conexão e operações de escrita no banco SQLite."""
    
    def __init__(self, db_path: str):
        """
        Inicializa o loader.
        
        Args:
            db_path: Caminho para o arquivo do banco SQLite
        """
        self.db_path = db_path
        self.logger = logging.getLogger(__name__)
        self.conn: Optional[sqlite3.Connection] = None
        self.cursor: Optional[sqlite3.Cursor] = None
    
    def _ensure_db_directory(self) -> None:
        """Garante que o diretório do banco existe."""
        db_dir = Path(self.db_path).parent
        db_dir.mkdir(parents=True, exist_ok=True)
    
    def connect(self) -> None:
        """Estabelece conexão com o banco SQLite."""
        try:
            self._ensure_db_directory()
            self.conn = sqlite3.connect(self.db_path)
            self.cursor = self.conn.cursor()
            self.logger.info(f"Conexão estabelecida com {self.db_path}")
        except Exception as e:
            self.logger.error(f"Erro ao conectar ao banco: {e}")
            raise
    
    def disconnect(self) -> None:
        """Fecha conexão com o banco."""
        if self.conn:
            try:
                self.conn.close()
                self.logger.info("Conexão fechada")
            except Exception as e:
                self.logger.error(f"Erro ao fechar conexão: {e}")
    
    def create_table(self) -> None:
        """Cria tabela search se não existir."""
        if not self.cursor:
            raise RuntimeError("Cursor não inicializado. Execute connect() primeiro.")
        
        try:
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
            self.logger.info("Tabela 'search' verificada/criada")
        except Exception as e:
            self.logger.error(f"Erro ao criar tabela: {e}")
            raise
    
    def insert_news_batch(self, news_items: List[Dict[str, str]]) -> int:
        """
        Insere lote de notícias no banco.
        
        Args:
            news_items: Lista de dicionários com dados das notícias
            
        Returns:
            Número de linhas inseridas
        """
        if not self.cursor:
            raise RuntimeError("Cursor não inicializado. Execute connect() primeiro.")
        
        if not news_items:
            self.logger.warning("Lista de notícias vazia - nada a inserir")
            return 0
        
        try:
            # Preparar dados para inserção
            dados = [
                (
                    item.get('termo', ''),
                    item.get('categoria', ''),
                    item.get('mes_inicio', ''),
                    item.get('mes_fim', ''),
                    item.get('titulo', ''),
                    item.get('descricao', ''),
                    item.get('data_noticia', '')
                )
                for item in news_items
            ]
            
            # Executar inserção em lote
            self.cursor.executemany("""
                INSERT INTO search (termo, categoria, mes_inicio, mes_fim, titulo, descricao, data_noticia)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, dados)
            
            self.conn.commit()
            rows_inserted = len(dados)
            self.logger.info(f"✅ {rows_inserted} notícias inseridas no banco")
            
            return rows_inserted
            
        except Exception as e:
            self.logger.error(f"Erro ao inserir notícias: {e}")
            self.conn.rollback()
            raise
    
    def get_table_stats(self) -> Dict[str, any]:
        """
        Retorna estatísticas da tabela search.
        
        Returns:
            Dicionário com estatísticas
        """
        if not self.cursor:
            raise RuntimeError("Cursor não inicializado. Execute connect() primeiro.")
        
        try:
            # Total de registros
            self.cursor.execute("SELECT COUNT(*) FROM search")
            total = self.cursor.fetchone()[0]
            
            # Data mais recente de coleta
            self.cursor.execute("SELECT MAX(data_coleta) FROM search")
            last_update = self.cursor.fetchone()[0]
            
            # Categorias únicas
            self.cursor.execute("SELECT COUNT(DISTINCT categoria) FROM search")
            unique_categories = self.cursor.fetchone()[0]
            
            # Termos únicos
            self.cursor.execute("SELECT COUNT(DISTINCT termo) FROM search")
            unique_terms = self.cursor.fetchone()[0]
            
            return {
                'total_records': total,
                'last_update': last_update,
                'unique_categories': unique_categories,
                'unique_terms': unique_terms
            }
        except Exception as e:
            self.logger.error(f"Erro ao obter estatísticas: {e}")
            return {}
    
    def check_existing_records(
        self,
        termo: str,
        mes_inicio: str,
        mes_fim: str
    ) -> int:
        """
        Verifica se já existem registros para o termo e período.
        
        Args:
            termo: Termo de pesquisa
            mes_inicio: Data início
            mes_fim: Data fim
            
        Returns:
            Número de registros existentes
        """
        if not self.cursor:
            raise RuntimeError("Cursor não inicializado. Execute connect() primeiro.")
        
        try:
            self.cursor.execute("""
                SELECT COUNT(*) FROM search
                WHERE termo = ? AND mes_inicio = ? AND mes_fim = ?
            """, (termo, mes_inicio, mes_fim))
            
            count = self.cursor.fetchone()[0]
            return count
        except Exception as e:
            self.logger.error(f"Erro ao verificar registros existentes: {e}")
            return 0
    
    def __enter__(self):
        """Context manager entry."""
        self.connect()
        self.create_table()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.disconnect()
