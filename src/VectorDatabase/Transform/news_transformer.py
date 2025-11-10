"""
Transformação de dados extraídos para formato de banco.
"""

import pandas as pd


class NewsTransformer:
    """Transforma dados de notícias para inserção no banco."""
    
    @staticmethod
    def preparar_para_insercao(df_noticias, termo, categoria, mes_inicio, mes_fim):
        """
        Prepara DataFrame de notícias para inserção no SQLite.
        
        Args:
            df_noticias: DataFrame com colunas titulo, descricao, data
            termo: Termo de busca utilizado
            categoria: Categoria do termo
            mes_inicio: Data início do período
            mes_fim: Data fim do período
        
        Returns:
            Lista de tuplas para INSERT
        """
        if len(df_noticias) == 0:
            return []
        
        dados = [
            (termo, categoria, mes_inicio, mes_fim, 
             row['titulo'], row['descricao'], row['data'])
            for _, row in df_noticias.iterrows()
        ]
        
        return dados
    
    @staticmethod
    def validar_dados(dados):
        """
        Valida dados antes da inserção.
        
        Args:
            dados: Lista de tuplas
        
        Returns:
            Dados validados (remove duplicatas, valores None, etc)
        """
        # Remove duplicatas mantendo primeira ocorrência
        dados_unicos = []
        titulos_vistos = set()
        
        for registro in dados:
            titulo = registro[4]  # índice do título
            if titulo and titulo not in titulos_vistos:
                dados_unicos.append(registro)
                titulos_vistos.add(titulo)
        
        return dados_unicos
