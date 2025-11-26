"""
Configuração e gerenciamento de termos de pesquisa e períodos.
"""

import json
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta


class ConfigLoader:
    """Carrega e gerencia configurações de pesquisa."""
    
    def __init__(self, config_path="../../data/pesquisas.json"):
        """
        Args:
            config_path: Caminho para arquivo JSON com termos
        """
        self.config_path = config_path
        self.termos = None
    
    def carregar_termos(self):
        """Carrega termos de pesquisa do JSON."""
        with open(self.config_path, "r", encoding="utf-8") as f:
            config = json.load(f)
        
        self.termos = config["termos_para_analise_de_sentimento_bolsa_brasileira"]
        return self.termos
    
    def processar_termo(self, termo_original):
        """
        Processa termo removendo aspas simples e mantendo duplas.
        
        Args:
            termo_original: Termo do JSON
        
        Returns:
            Termo processado para busca
        """
        if termo_original.startswith("'") and termo_original.endswith("'"):
            return f'"{termo_original[1:-1]}"'
        return termo_original


class PeriodGenerator:
    """Gera períodos mensais para busca."""
    
    @staticmethod
    def gerar_ultimos_meses(quantidade=1, offset=0):
        """
        Gera lista de períodos mensais.
        
        Args:
            quantidade: Número de meses para gerar (padrão 1)
            offset: Quantos meses voltar (0=mês atual, 1=mês anterior, etc)
        
        Returns:
            Lista de dicts com inicio, fim, nome
        """
        hoje = datetime.now()
        meses = []
        
        for i in range(offset, offset + quantidade):
            mes_fim = hoje - relativedelta(months=i)
            mes_inicio = mes_fim.replace(day=1)
            ultimo_dia = (mes_inicio + relativedelta(months=1) - timedelta(days=1)).day
            mes_fim = mes_inicio.replace(day=ultimo_dia)
            
            meses.append({
                'inicio': mes_inicio.strftime("%m/%d/%Y"),
                'fim': mes_fim.strftime("%m/%d/%Y"),
                'nome': mes_inicio.strftime("%Y-%m")
            })
        
        return meses
