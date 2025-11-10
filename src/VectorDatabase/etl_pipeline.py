"""
Orquestrador principal do pipeline ETL de scraping de notícias.
"""

import time
import random
import logging
import sys
from datetime import datetime

from Extract.google_news_scraper import GoogleNewsScraper
from Extract.config_loader import ConfigLoader, PeriodGenerator
from Transform.news_transformer import NewsTransformer
from Load.database_loader import DatabaseLoader


class ETLOrchestrator:
    """Orquestra o pipeline completo de Extract, Transform e Load."""
    
    def __init__(self, config_path="../../data/pesquisas.json", db_path="../../data/market_data.db"):
        """
        Args:
            config_path: Caminho para JSON com termos
            db_path: Caminho para banco SQLite
        """
        self.scraper = GoogleNewsScraper()
        self.config_loader = ConfigLoader(config_path)
        self.transformer = NewsTransformer()
        self.db_path = db_path
        self.logger = None
    
    def _configurar_logging(self):
        """Configura sistema de logging."""
        log_filename = f"../../data/scraping_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s | %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S',
            handlers=[
                logging.FileHandler(log_filename, encoding='utf-8'),
                logging.StreamHandler(sys.stdout)
            ]
        )
        self.logger = logging.getLogger()
        return log_filename
    
    def _calcular_total_buscas(self, termos, meses):
        """Calcula total de buscas que serão executadas."""
        total = 0
        for conteudo in termos.values():
            if isinstance(conteudo, list):
                total += len(conteudo) * len(meses)
        return total
    
    def executar(self):
        """Executa pipeline ETL completo."""
        log_filename = self._configurar_logging()
        
        self.logger.info("=" * 60)
        self.logger.info("🚀 INICIANDO SCRAPING DE NOTÍCIAS")
        self.logger.info("=" * 60)
        
        # Extract: Carregar configurações
        termos = self.config_loader.carregar_termos()
        meses = PeriodGenerator.gerar_ultimos_meses(12)
        
        total_buscas = self._calcular_total_buscas(termos, meses)
        
        self.logger.info(f"📅 Processando {len(meses)} meses...")
        self.logger.info(f"🎯 Total de buscas planejadas: {total_buscas}")
        self.logger.info(f"⏱️ Tempo estimado: {total_buscas * 10 / 60:.1f} minutos")
        self.logger.info(f"💾 Log sendo salvo em: {log_filename}\n")
        
        # Load: Conectar ao banco
        with DatabaseLoader(self.db_path) as db:
            db.criar_tabela()
            
            total_termos = 0
            total_processado = 0
            total_noticias = 0
            
            # Processar cada categoria
            for categoria_nome, conteudo in termos.items():
                if not isinstance(conteudo, list):
                    continue
                
                self.logger.info(f"\n{'=' * 60}")
                self.logger.info(f"📂 Categoria: {categoria_nome}")
                self.logger.info(f"{'=' * 60}")
                
                for termo_original in conteudo:
                    total_termos += 1
                    
                    # Transform: Processar termo
                    termo = self.config_loader.processar_termo(termo_original)
                    
                    self.logger.info(f"\n🔍 Processando: {termo}")
                    
                    for idx_mes, mes in enumerate(meses, 1):
                        # Progresso
                        progresso = (total_processado / total_buscas) * 100
                        self.logger.info(
                            f"  📆 Mês {idx_mes}/{len(meses)}: {mes['nome']} | "
                            f"📊 {progresso:.1f}% ({total_processado}/{total_buscas})"
                        )
                        
                        try:
                            # Extract: Buscar notícias
                            df_noticias = self.scraper.buscar(
                                termo, mes['inicio'], mes['fim']
                            )
                            
                            if len(df_noticias) > 0:
                                # Transform: Preparar dados
                                dados = self.transformer.preparar_para_insercao(
                                    df_noticias, termo, categoria_nome, 
                                    mes['inicio'], mes['fim']
                                )
                                
                                # Transform: Validar dados
                                dados_validados = self.transformer.validar_dados(dados)
                                
                                # Load: Inserir no banco
                                registros_inseridos = db.inserir_noticias(dados_validados)
                                
                                total_noticias += registros_inseridos
                                self.logger.info(f"     ✅ {registros_inseridos} notícias salvas")
                            else:
                                self.logger.info(f"     ⚠️ Nenhuma notícia encontrada")
                            
                        except Exception as e:
                            self.logger.error(f"     ❌ ERRO: {e}")
                        
                        total_processado += 1
                        
                        # Delay entre buscas
                        delay = random.uniform(5, 15)
                        buscas_restantes = total_buscas - total_processado
                        tempo_restante_min = (buscas_restantes * 10) / 60
                        
                        self.logger.info(
                            f"     ⏳ Aguardando {delay:.1f}s | "
                            f"⏱️ Restam ~{tempo_restante_min:.1f}min"
                        )
                        time.sleep(delay)
        
        # Estatísticas finais
        self.logger.info(f"\n{'=' * 60}")
        self.logger.info(f"🎉 CONCLUÍDO! 100% ✅")
        self.logger.info(f"{'=' * 60}")
        self.logger.info(f"📊 Estatísticas Finais:")
        self.logger.info(f"   • Total de termos processados: {total_termos}")
        self.logger.info(f"   • Total de buscas realizadas: {total_processado}")
        self.logger.info(f"   • Total de notícias coletadas: {total_noticias}")
        if total_processado > 0:
            self.logger.info(f"   • Média de notícias por busca: {total_noticias/total_processado:.1f}")
            self.logger.info(f"   • Taxa de sucesso: {(total_noticias/total_processado)*100:.1f}%")
        self.logger.info(f"   • Log salvo em: {log_filename}")
        self.logger.info(f"{'=' * 60}")


def main():
    """Ponto de entrada do pipeline ETL."""
    orchestrator = ETLOrchestrator()
    orchestrator.executar()


if __name__ == "__main__":
    main()
