"""
ETL Pipeline para coleta de notícias do Google News.
Orquestra os processos de Extract, Transform e Load.
"""

import json
import logging
import sys
import time
import random
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta
from pathlib import Path
from typing import Dict, List, Optional

# Importações absolutas para permitir execução standalone
try:
    from .Extract import GoogleNewsScraper
    from .Transform import NewsTransformer
    from .Load import DatabaseLoader
except ImportError:
    # Fallback para importação absoluta quando executado standalone
    from Extract.google_news_scraper import GoogleNewsScraper
    from Transform.news_transformer import NewsTransformer
    from Load.database_loader import DatabaseLoader


class NewsETLPipeline:
    """Orquestrador do pipeline ETL de notícias."""
    
    def __init__(
        self,
        config_path: str = "data/pesquisas.json",
        db_path: str = "data/market_data.db",
        log_dir: str = "data",
        max_retries: int = 3
    ):
        """
        Inicializa o pipeline ETL.
        
        Args:
            config_path: Caminho para o arquivo JSON com termos de pesquisa
            db_path: Caminho para o banco SQLite
            log_dir: Diretório para salvar logs
            max_retries: Número máximo de tentativas por busca
        """
        self.config_path = config_path
        self.db_path = db_path
        self.log_dir = log_dir
        self.max_retries = max_retries
        
        # Inicializar componentes
        self.scraper = GoogleNewsScraper(max_retries=max_retries)
        self.transformer = NewsTransformer()
        self.db_loader = DatabaseLoader(db_path)
        
        # Estatísticas
        self.stats = {
            'total_termos': 0,
            'total_buscas': 0,
            'total_noticias': 0,
            'buscas_sucesso': 0,
            'buscas_falha': 0
        }
        
        # Configurar logging
        self._setup_logging()
    
    def _setup_logging(self) -> None:
        """Configura sistema de logging."""
        Path(self.log_dir).mkdir(parents=True, exist_ok=True)
        
        log_filename = f"{self.log_dir}/scraping_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s | %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S',
            handlers=[
                logging.FileHandler(log_filename, encoding='utf-8'),
                logging.StreamHandler(sys.stdout)
            ]
        )
        
        self.logger = logging.getLogger(__name__)
        self.log_filename = log_filename
    
    def _load_search_terms(self) -> Dict:
        """
        Carrega termos de pesquisa do arquivo JSON.
        
        Returns:
            Dicionário com termos organizados por categoria
        """
        try:
            with open(self.config_path, "r", encoding="utf-8") as f:
                pesquisas = json.load(f)
            
            # Extrair termos da estrutura JSON
            termos_dict = pesquisas.get("termos_para_analise_de_sentimento_bolsa_brasileira", {})
            
            self.logger.info(f"✅ Termos de pesquisa carregados de {self.config_path}")
            return termos_dict
            
        except FileNotFoundError:
            self.logger.error(f"❌ Arquivo não encontrado: {self.config_path}")
            raise
        except json.JSONDecodeError as e:
            self.logger.error(f"❌ Erro ao decodificar JSON: {e}")
            raise
    
    def _get_oldest_month_in_db(self) -> Optional[datetime]:
        """
        Obtém o mês mais antigo no banco de dados.
        
        Returns:
            Datetime do mês mais antigo ou None se banco vazio
        """
        try:
            self.db_loader.connect()
            cursor = self.db_loader.cursor
            
            cursor.execute("""
                SELECT MIN(mes_inicio) FROM search
            """)
            
            result = cursor.fetchone()
            self.db_loader.disconnect()
            
            if result and result[0]:
                # Converter de "MM/DD/YYYY" para datetime
                return datetime.strptime(result[0], "%m/%d/%Y")
            
            return None
            
        except Exception as e:
            self.logger.warning(f"Erro ao buscar mês mais antigo: {e}")
            return None
    
    def _generate_month_ranges(self, num_months: int = 12, auto_detect: bool = False) -> List[Dict[str, str]]:
        """
        Gera lista de intervalos mensais para coleta.
        
        Args:
            num_months: Número de meses retroativos (ignorado se auto_detect=True)
            auto_detect: Se True, detecta automaticamente o próximo mês a coletar
            
        Returns:
            Lista de dicionários com inicio, fim e nome do mês
        """
        meses = []
        
        if auto_detect:
            # Detectar o mês mais antigo no banco
            oldest_month = self._get_oldest_month_in_db()
            
            if oldest_month:
                # Coletar o mês anterior ao mais antigo
                mes_a_coletar = oldest_month - relativedelta(months=1)
                self.logger.info(f"🔍 Mês mais antigo no banco: {oldest_month.strftime('%Y-%m')}")
                self.logger.info(f"📅 Coletando mês anterior: {mes_a_coletar.strftime('%Y-%m')}")
            else:
                # Banco vazio, começar do mês atual
                mes_a_coletar = datetime.now()
                self.logger.info("📂 Banco vazio - iniciando do mês atual")
            
            # Gerar apenas 1 mês
            mes_inicio = mes_a_coletar.replace(day=1)
            ultimo_dia = (mes_inicio + relativedelta(months=1) - timedelta(days=1)).day
            mes_fim = mes_inicio.replace(day=ultimo_dia)
            
            meses.append({
                'inicio': mes_inicio.strftime("%m/%d/%Y"),
                'fim': mes_fim.strftime("%m/%d/%Y"),
                'nome': mes_inicio.strftime("%Y-%m")
            })
        else:
            # Modo manual: gerar N meses retroativos
            hoje = datetime.now()
            
            for i in range(num_months):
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
    
    def _calculate_total_searches(
        self,
        termos_dict: Dict,
        num_months: int
    ) -> int:
        """
        Calcula total de buscas planejadas.
        
        Args:
            termos_dict: Dicionário com categorias e termos
            num_months: Número de meses
            
        Returns:
            Total de buscas
        """
        total = 0
        for categoria_nome, conteudo in termos_dict.items():
            if isinstance(conteudo, list):
                total += len(conteudo) * num_months
        return total
    
    def run(self, num_months: int = 12, delay_range: tuple = (5, 15), auto_detect: bool = True) -> None:
        """
        Executa o pipeline ETL completo.
        
        Args:
            num_months: Número de meses retroativos para coletar (ignorado se auto_detect=True)
            delay_range: Tupla (min, max) para delay entre buscas em segundos
            auto_detect: Se True, detecta automaticamente o próximo mês a coletar (padrão: True)
        """
        self.logger.info("=" * 60)
        self.logger.info("🚀 INICIANDO PIPELINE ETL DE NOTÍCIAS")
        self.logger.info("=" * 60)
        
        # Carregar configurações
        termos_dict = self._load_search_terms()
        meses = self._generate_month_ranges(num_months, auto_detect=auto_detect)
        total_buscas_planejadas = self._calculate_total_searches(termos_dict, len(meses))
        
        self.logger.info(f"📅 Processando {len(meses)} meses")
        self.logger.info(f"🎯 Total de buscas planejadas: {total_buscas_planejadas}")
        self.logger.info(f"⏱️ Tempo estimado: {total_buscas_planejadas * 12 / 60:.1f} minutos")  # Atualizado de 10 para 12
        self.logger.info(f"💾 Log sendo salvo em: {self.log_filename}\n")
        
        # Conectar ao banco
        self.db_loader.connect()
        self.db_loader.create_table()
        
        try:
            # Processar cada categoria
            total_processado = 0
            
            for categoria_nome, conteudo in termos_dict.items():
                if not isinstance(conteudo, list):
                    continue
                
                self.logger.info(f"\n{'=' * 60}")
                self.logger.info(f"📂 Categoria: {categoria_nome}")
                self.logger.info(f"{'=' * 60}")
                
                for termo_original in conteudo:
                    self.stats['total_termos'] += 1
                    
                    # Normalizar termo
                    if termo_original.startswith("'") and termo_original.endswith("'"):
                        termo = f'"{termo_original[1:-1]}"'
                    else:
                        termo = termo_original
                    
                    self.logger.info(f"\n🔍 Processando: {termo}")
                    
                    for idx_mes, mes in enumerate(meses, 1):
                        self.stats['total_buscas'] += 1
                        total_processado += 1
                        
                        # Calcular e exibir progresso
                        progresso = (total_processado / total_buscas_planejadas) * 100
                        self.logger.info(
                            f"  📆 Mês {idx_mes}/{len(meses)}: {mes['nome']} | "
                            f"📊 {progresso:.1f}% ({total_processado}/{total_buscas_planejadas})"
                        )
                        
                        try:
                            # EXTRACT: Buscar notícias
                            df_noticias = self.scraper.buscar_noticias(
                                termo,
                                mes['inicio'],
                                mes['fim']
                            )
                            
                            if len(df_noticias) > 0:
                                # TRANSFORM: Processar e validar dados
                                transformed_data = self.transformer.transform_news(
                                    df_noticias,
                                    termo,
                                    categoria_nome,
                                    mes['inicio'],
                                    mes['fim']
                                )
                                
                                if transformed_data:
                                    # LOAD: Inserir no banco
                                    rows_inserted = self.db_loader.insert_news_batch(transformed_data)
                                    self.stats['total_noticias'] += rows_inserted
                                    self.stats['buscas_sucesso'] += 1
                                    self.logger.info(f"     ✅ {rows_inserted} notícias salvas")
                                else:
                                    self.logger.info(f"     ⚠️ Nenhuma notícia válida após transformação")
                            else:
                                self.logger.info(f"     ⚠️ Nenhuma notícia encontrada")
                            
                        except Exception as e:
                            self.stats['buscas_falha'] += 1
                            self.logger.error(f"     ❌ ERRO: {e}")
                        
                        # Delay entre buscas com estimativa de tempo restante
                        delay = random.uniform(*delay_range)
                        buscas_restantes = total_buscas_planejadas - total_processado
                        tempo_restante_min = (buscas_restantes * 12) / 60  # Aumentado de 10 para 12
                        
                        if total_processado < total_buscas_planejadas:
                            self.logger.info(
                                f"     ⏳ Aguardando {delay:.1f}s | "
                                f"⏱️ Restam ~{tempo_restante_min:.1f}min"
                            )
                            time.sleep(delay)
            
        finally:
            # Desconectar do banco
            self.db_loader.disconnect()
        
        # Estatísticas finais
        self._print_final_stats()
    
    def _print_final_stats(self) -> None:
        """Imprime estatísticas finais da execução."""
        self.logger.info(f"\n{'=' * 60}")
        self.logger.info(f"🎉 PIPELINE CONCLUÍDO! 100% ✅")
        self.logger.info(f"{'=' * 60}")
        self.logger.info(f"📊 Estatísticas Finais:")
        self.logger.info(f"   • Total de termos processados: {self.stats['total_termos']}")
        self.logger.info(f"   • Total de buscas realizadas: {self.stats['total_buscas']}")
        self.logger.info(f"   • Buscas com sucesso: {self.stats['buscas_sucesso']}")
        self.logger.info(f"   • Buscas com falha: {self.stats['buscas_falha']}")
        self.logger.info(f"   • Total de notícias coletadas: {self.stats['total_noticias']}")
        
        if self.stats['total_buscas'] > 0:
            media = self.stats['total_noticias'] / self.stats['total_buscas']
            taxa_sucesso = (self.stats['buscas_sucesso'] / self.stats['total_buscas']) * 100
            self.logger.info(f"   • Média de notícias por busca: {media:.1f}")
            self.logger.info(f"   • Taxa de sucesso: {taxa_sucesso:.1f}%")
        
        # Estatísticas do banco
        db_stats = self.db_loader.get_table_stats() if hasattr(self.db_loader, 'get_table_stats') else {}
        if db_stats:
            self.logger.info(f"\n📂 Estatísticas do Banco:")
            self.logger.info(f"   • Total de registros: {db_stats.get('total_records', 'N/A')}")
            self.logger.info(f"   • Última atualização: {db_stats.get('last_update', 'N/A')}")
            self.logger.info(f"   • Categorias únicas: {db_stats.get('unique_categories', 'N/A')}")
            self.logger.info(f"   • Termos únicos: {db_stats.get('unique_terms', 'N/A')}")
        
        self.logger.info(f"\n💾 Log salvo em: {self.log_filename}")
        self.logger.info(f"{'=' * 60}")


def main():
    """Função principal para execução standalone do pipeline."""
    # Criar e executar pipeline
    pipeline = NewsETLPipeline(
        config_path="data/pesquisas.json",
        db_path="data/market_data.db",
        log_dir="data",
        max_retries=3
    )
    
    # Executar com detecção automática do próximo mês (padrão)
    # Para coletar múltiplos meses manualmente, use: auto_detect=False, num_months=12
    pipeline.run(auto_detect=True, delay_range=(8, 20))  # Aumentado de (5, 15) para (8, 20)


if __name__ == "__main__":
    main()
