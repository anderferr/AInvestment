"""
Módulo Extract: Scraping de notícias do Google News.
Responsável por buscar notícias com filtros de data e anti-detecção.
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from bs4 import BeautifulSoup
import pandas as pd
import time
import random
from typing import Dict, List, Optional
import logging


class GoogleNewsScraper:
    """Scraper para Google News com anti-detecção e retry logic."""
    
    USER_AGENTS = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ]
    
    def __init__(self, max_retries: int = 3, headless: bool = True):
        """
        Inicializa o scraper.
        
        Args:
            max_retries: Número máximo de tentativas em caso de erro
            headless: Se True, executa Chrome em modo headless
        """
        self.max_retries = max_retries
        self.headless = headless
        self.logger = logging.getLogger(__name__)
    
    def _setup_driver(self) -> webdriver.Chrome:
        """Configura o Chrome WebDriver com anti-detecção e limpeza de cache."""
        chrome_options = Options()
        
        if self.headless:
            chrome_options.add_argument("--headless=new")
        
        # Anti-detecção
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument(f"user-agent={random.choice(self.USER_AGENTS)}")
        chrome_options.add_argument("--window-size=1920,1080")
        chrome_options.add_argument("--disable-extensions")
        chrome_options.add_argument("--disable-dev-tools")
        chrome_options.add_argument("--disable-logging")
        chrome_options.add_argument("--log-level=3")
        
        # NOVO: Melhorias para evitar bloqueios
        chrome_options.add_argument("--disable-cache")
        chrome_options.add_argument("--disk-cache-size=0")
        chrome_options.add_argument("--disable-application-cache")
        chrome_options.add_argument("--incognito")
        chrome_options.add_argument("--disable-web-security")
        chrome_options.add_argument("--disable-features=IsolateOrigins,site-per-process")
        
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation", "enable-logging"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        
        driver = webdriver.Chrome(options=chrome_options)
        driver.set_page_load_timeout(45)  # Aumentado de 30 para 45 segundos
        
        # Scripts para mascarar automação
        driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        driver.execute_cdp_cmd('Network.setUserAgentOverride', {"userAgent": random.choice(self.USER_AGENTS)})
        driver.execute_script("Object.defineProperty(navigator, 'plugins', {get: () => [1, 2, 3, 4, 5]})")
        driver.execute_script("Object.defineProperty(navigator, 'languages', {get: () => ['pt-BR', 'pt', 'en-US', 'en']})")
        
        return driver
    
    def _clear_driver_cache(self, driver: webdriver.Chrome) -> None:
        """Limpa cache, cookies e storage do driver."""
        try:
            driver.delete_all_cookies()
            driver.execute_script("window.localStorage.clear();")
            driver.execute_script("window.sessionStorage.clear();")
        except Exception as e:
            self.logger.warning(f"Erro ao limpar cache: {e}")
    
    def _simulate_human_typing(self, element, text: str) -> None:
        """Simula digitação humana com delays aleatórios."""
        for char in text:
            element.send_keys(char)
            time.sleep(random.uniform(0.05, 0.15))
    
    def _extract_news_from_html(self, html_content: str) -> List[Dict[str, str]]:
        """
        Extrai notícias do HTML usando BeautifulSoup.
        
        Args:
            html_content: HTML da página de resultados
            
        Returns:
            Lista de dicionários com titulo, descricao e data
        """
        soup = BeautifulSoup(html_content, 'html.parser')
        news_containers = soup.find_all("div", class_="SoAPf")
        
        noticias = []
        for container in news_containers:
            try:
                titulo_tag = container.find("div", class_="n0jPhd ynAwRc MBeuO nDgy9d")
                titulo = titulo_tag.get_text(strip=True) if titulo_tag else ""
                
                descricao_tag = container.find("div", class_="GI74Re nDgy9d")
                descricao = descricao_tag.get_text(strip=True) if descricao_tag else ""
                
                data_tag = container.find("span", {"data-ts": True})
                data = data_tag.get_text(strip=True) if data_tag else ""
                
                if titulo:
                    noticias.append({
                        'titulo': titulo,
                        'descricao': descricao,
                        'data': data
                    })
            except Exception as e:
                self.logger.warning(f"Erro ao extrair notícia: {e}")
                continue
        
        return noticias
    
    def buscar_noticias(
        self,
        termo: str,
        data_inicio: str,
        data_fim: str
    ) -> pd.DataFrame:
        """
        Busca notícias no Google News com filtro de data.
        
        Args:
            termo: Termo de pesquisa (pode incluir aspas para busca exata)
            data_inicio: Data inicial no formato "MM/DD/YYYY"
            data_fim: Data final no formato "MM/DD/YYYY"
        
        Returns:
            DataFrame com colunas: titulo, descricao, data
        """
        for tentativa in range(1, self.max_retries + 1):
            driver = None
            try:
                driver = self._setup_driver()
                
                # Acessar Google e buscar
                time.sleep(random.uniform(3, 6))  # Aumentado de 2-4 para 3-6
                driver.get("https://www.google.com")
                time.sleep(random.uniform(3, 5))  # Aumentado de 2-4 para 3-5
                
                search_box = driver.find_element(By.NAME, "q")
                self._simulate_human_typing(search_box, termo)
                time.sleep(random.uniform(0.5, 1.2))  # Aumentado de 0.3-0.8
                search_box.send_keys(Keys.RETURN)
                time.sleep(random.uniform(3, 6))  # Aumentado de 2-4 para 3-6
                
                # Navegar para aba Notícias
                news_tab = WebDriverWait(driver, 20).until(  # Aumentado de 15 para 20
                    EC.element_to_be_clickable((By.LINK_TEXT, "Notícias"))
                )
                time.sleep(random.uniform(1, 2))  # Aumentado de 0.5-1.5
                news_tab.click()
                time.sleep(random.uniform(3, 5))  # Aumentado de 2-4
                
                # Limpar cache após navegação inicial
                self._clear_driver_cache(driver)
                
                # Abrir ferramentas de filtro
                tools_button = WebDriverWait(driver, 20).until(  # Aumentado de 15 para 20
                    EC.element_to_be_clickable((By.CSS_SELECTOR, "#hdtb-tls .R1QWuf"))
                )
                time.sleep(random.uniform(0.5, 1.2))  # Aumentado
                tools_button.click()
                time.sleep(random.uniform(1.5, 2.5))  # Aumentado de 1-2
                
                # Abrir dropdown de data
                recent_buttons = WebDriverWait(driver, 20).until(  # Aumentado de 15 para 20
                    EC.presence_of_all_elements_located((By.XPATH, "//div[@class='mTpL7c XhWQv sjVJQd rNHry']"))
                )
                time.sleep(random.uniform(0.5, 1))  # Aumentado de 0.3-0.7
                recent_buttons[1].click()
                time.sleep(random.uniform(1.5, 2.5))  # Aumentado de 1-2
                
                # Selecionar intervalo personalizado
                custom_range = WebDriverWait(driver, 20).until(  # Aumentado de 15 para 20
                    EC.element_to_be_clickable((By.XPATH, "//div[@class='XhWQv sjVJQd rNHry' and contains(., 'Intervalo personalizado')]"))
                )
                time.sleep(random.uniform(0.5, 1))  # Aumentado de 0.3-0.7
                custom_range.click()
                time.sleep(random.uniform(1.5, 2.5))  # Aumentado de 1-2
                
                # Preencher datas
                start_date = WebDriverWait(driver, 20).until(  # Aumentado de 15 para 20
                    EC.presence_of_element_located((By.ID, "OouJcb"))
                )
                start_date.clear()
                time.sleep(random.uniform(0.3, 0.7))  # Aumentado de 0.2-0.5
                start_date.send_keys(data_inicio)
                time.sleep(random.uniform(0.7, 1.3))  # Aumentado de 0.5-1
                
                end_date = driver.find_element(By.ID, "rzG2be")
                end_date.clear()
                time.sleep(random.uniform(0.3, 0.7))  # Aumentado de 0.2-0.5
                end_date.send_keys(data_fim)
                time.sleep(random.uniform(0.7, 1.3))  # Aumentado de 0.5-1
                
                # Aplicar filtro
                go_button = WebDriverWait(driver, 20).until(  # Aumentado de 15 para 20
                    EC.element_to_be_clickable((By.XPATH, "//g-button[@class='Ru1Ao BwGU8e fE5Rge']"))
                )
                time.sleep(random.uniform(0.5, 1))  # Aumentado de 0.3-0.7
                go_button.click()
                time.sleep(random.uniform(4, 7))  # Aumentado de 3-5 para 4-7
                
                # Extrair notícias
                html_content = driver.page_source
                noticias = self._extract_news_from_html(html_content)
                
                # Limpar cache antes de fechar
                self._clear_driver_cache(driver)
                
                driver.quit()
                return pd.DataFrame(noticias)
                
            except Exception as e:
                # Garantir limpeza do driver
                if driver:
                    try:
                        self._clear_driver_cache(driver)
                        driver.quit()
                    except:
                        pass
                
                # Retry com backoff exponencial
                if tentativa < self.max_retries:
                    wait_time = random.uniform(8, 15) * tentativa  # Aumentado de 5-10
                    self.logger.warning(f"Tentativa {tentativa} falhou. Aguardando {wait_time:.1f}s...")
                    time.sleep(wait_time)
                else:
                    self.logger.error(f"Falha após {self.max_retries} tentativas: {e}")
                    raise e
        
        return pd.DataFrame()
