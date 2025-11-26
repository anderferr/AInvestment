"""
Módulo Transform: Transformação e validação de dados de notícias.
Responsável por limpar, validar e formatar dados extraídos.
"""

import pandas as pd
from typing import Dict, List, Optional
from datetime import datetime
import logging


class NewsTransformer:
    """Transforma e valida dados de notícias extraídos."""
    
    def __init__(self):
        """Inicializa o transformador."""
        self.logger = logging.getLogger(__name__)
    
    def _clean_text(self, text: str) -> str:
        """
        Remove caracteres indesejados e normaliza texto.
        
        Args:
            text: Texto a ser limpo
            
        Returns:
            Texto limpo
        """
        if not text:
            return ""
        
        # Remove espaços extras
        text = " ".join(text.split())
        
        # Remove caracteres de controle
        text = "".join(char for char in text if ord(char) >= 32 or char == '\n')
        
        return text.strip()
    
    def _normalize_search_term(self, termo: str) -> str:
        """
        Normaliza termo de pesquisa (converte aspas simples em duplas).
        
        Args:
            termo: Termo original
            
        Returns:
            Termo normalizado
        """
        if termo.startswith("'") and termo.endswith("'"):
            return f'"{termo[1:-1]}"'
        return termo
    
    def _validate_news_item(self, item: Dict[str, str]) -> bool:
        """
        Valida se uma notícia contém dados mínimos necessários.
        
        Args:
            item: Dicionário com dados da notícia
            
        Returns:
            True se válido, False caso contrário
        """
        # Deve ter pelo menos um título
        if not item.get('titulo'):
            return False
        
        # Título deve ter tamanho mínimo
        if len(item.get('titulo', '').strip()) < 10:
            return False
        
        return True
    
    def transform_news(
        self,
        df: pd.DataFrame,
        termo: str,
        categoria: str,
        mes_inicio: str,
        mes_fim: str
    ) -> List[Dict[str, str]]:
        """
        Transforma DataFrame de notícias em lista de dicionários prontos para inserção.
        
        Args:
            df: DataFrame com colunas titulo, descricao, data
            termo: Termo de pesquisa original
            categoria: Categoria do termo
            mes_inicio: Data início da pesquisa (MM/DD/YYYY)
            mes_fim: Data fim da pesquisa (MM/DD/YYYY)
            
        Returns:
            Lista de dicionários com dados transformados
        """
        if df.empty:
            self.logger.info("DataFrame vazio - nenhuma notícia para transformar")
            return []
        
        # Normalizar termo de pesquisa
        termo_normalizado = self._normalize_search_term(termo)
        
        transformed_data = []
        valid_count = 0
        invalid_count = 0
        
        for _, row in df.iterrows():
            # Criar item com dados básicos
            item = {
                'titulo': self._clean_text(row.get('titulo', '')),
                'descricao': self._clean_text(row.get('descricao', '')),
                'data_noticia': self._clean_text(row.get('data', ''))
            }
            
            # Validar item
            if not self._validate_news_item(item):
                invalid_count += 1
                self.logger.debug(f"Item inválido descartado: {item.get('titulo', 'SEM TÍTULO')[:50]}")
                continue
            
            # Adicionar metadados
            item.update({
                'termo': termo_normalizado,
                'categoria': categoria,
                'mes_inicio': mes_inicio,
                'mes_fim': mes_fim
            })
            
            transformed_data.append(item)
            valid_count += 1
        
        self.logger.info(f"Transformação concluída: {valid_count} válidos, {invalid_count} descartados")
        
        return transformed_data
    
    def enrich_with_timestamp(self, items: List[Dict[str, str]]) -> List[Dict[str, str]]:
        """
        Adiciona timestamp de coleta aos itens.
        
        Args:
            items: Lista de dicionários com notícias
            
        Returns:
            Lista atualizada com data_coleta
        """
        timestamp = datetime.now().isoformat()
        
        for item in items:
            item['data_coleta'] = timestamp
        
        return items
    
    def get_statistics(self, items: List[Dict[str, str]]) -> Dict[str, any]:
        """
        Calcula estatísticas dos dados transformados.
        
        Args:
            items: Lista de dicionários com notícias
            
        Returns:
            Dicionário com estatísticas
        """
        if not items:
            return {
                'total': 0,
                'with_description': 0,
                'with_date': 0
            }
        
        return {
            'total': len(items),
            'with_description': sum(1 for item in items if item.get('descricao')),
            'with_date': sum(1 for item in items if item.get('data_noticia')),
            'avg_title_length': sum(len(item.get('titulo', '')) for item in items) / len(items),
            'avg_description_length': sum(len(item.get('descricao', '')) for item in items) / len(items)
        }
