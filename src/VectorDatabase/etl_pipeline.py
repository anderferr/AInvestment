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
        self.contador_buscas = 0  # Contador global de buscas
    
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
    
    def _pausa_estrategica(self, motivo, segundos_min, segundos_max):
        """
        Executa pausa estratégica com log.
        
        Args:
            motivo: Descrição do motivo da pausa
            segundos_min: Tempo mínimo de pausa
            segundos_max: Tempo máximo de pausa
        """
        tempo_pausa = random.uniform(segundos_min, segundos_max)
        self.logger.info(f"     ⏸️ PAUSA ESTRATÉGICA ({motivo}): {tempo_pausa:.1f}s")
        time.sleep(tempo_pausa)
    
    def _verificar_restart_necessario(self):
        """
        Verifica se é necessário fazer restart do scraper.
        
        Returns:
            True se restart foi executado
        """
        if self.scraper.precisa_restart():
            self.logger.info(f"     🔄 RESTART PREVENTIVO - {self.scraper.buscas_desde_restart} buscas completadas")
            self.scraper.resetar_contadores()
            self._pausa_estrategica("reinicialização do driver", 15, 30)
            return True
        return False
    
    def _verificar_falhas_excessivas(self):
        """
        Verifica se há falhas excessivas e executa pausa longa.
        
        Returns:
            True se houve pausa por falhas
        """
        if self.scraper.tem_falhas_excessivas():
            self.logger.warning(
                f"     ⚠️ DETECTADAS {self.scraper.falhas_consecutivas} FALHAS CONSECUTIVAS - "
                f"Pausando por segurança"
            )
            self._pausa_estrategica("proteção contra bloqueio", 180, 300)
            self.scraper.resetar_contadores()
            return True
        return False
    
    def executar(self):
        """Executa pipeline ETL completo."""
        log_filename = self._configurar_logging()
        
        self.logger.info("=" * 60)
        self.logger.info("🚀 INICIANDO SCRAPING DE NOTÍCIAS")
        self.logger.info("=" * 60)
        
        # Extract: Carregar configurações
        termos = self.config_loader.carregar_termos()
        meses = PeriodGenerator.gerar_ultimos_meses(1, offset=3)  # Agosto 2025
        
        total_buscas = self._calcular_total_buscas(termos, meses)
        
        # Estimativa de tempo:
        # - Apenas 1 mês (90 buscas ao invés de 1080)
        # - Delay entre pesquisas: 20-30s (média 25s)
        # - Tempo de execução da busca: ~30-40s (média 35s)
        tempo_total_min = (total_buscas * 60) / 60  # ~60s por busca total
        
        self.logger.info(f"📅 Processando {len(meses)} mês(es)...")
        self.logger.info(f"🎯 Total de buscas planejadas: {total_buscas}")
        self.logger.info(f"⏱️ Tempo estimado: {tempo_total_min:.1f} minutos (~{tempo_total_min/60:.1f} horas)")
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
                        self.contador_buscas += 1
                        
                        # PAUSA ESTRATÉGICA: Delay maior entre cada pesquisa (20-30s)
                        if total_processado < total_buscas:
                            delay = random.uniform(20, 30)
                            buscas_restantes = total_buscas - total_processado
                            tempo_restante_min = (buscas_restantes * 25) / 60  # média de 25s por busca
                            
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
