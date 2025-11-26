"""
Extração de notícias do Google News com anti-detecção e retry.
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


class GoogleNewsScraper:
    """Scraper para extração de notícias do Google News."""
    
    USER_AGENTS = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ]
    
    def __init__(self, max_tentativas=3):
        """
        Args:
            max_tentativas: Número de tentativas em caso de erro
        """
        self.max_tentativas = max_tentativas
        self.buscas_desde_restart = 0
        self.falhas_consecutivas = 0
    
    def _configurar_driver(self):
        """Configura ChromeDriver com anti-detecção."""
        chrome_options = Options()
        chrome_options.add_argument("--headless=new")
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
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation", "enable-logging"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        
        driver = webdriver.Chrome(options=chrome_options)
        driver.set_page_load_timeout(30)
        
        # Scripts para mascarar automação
        driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        driver.execute_cdp_cmd('Network.setUserAgentOverride', {"userAgent": random.choice(self.USER_AGENTS)})
        driver.execute_script("Object.defineProperty(navigator, 'plugins', {get: () => [1, 2, 3, 4, 5]})")
        driver.execute_script("Object.defineProperty(navigator, 'languages', {get: () => ['pt-BR', 'pt', 'en-US', 'en']})")
        
        return driver
    
    def _simular_digitacao(self, elemento, texto):
        """Simula digitação humana."""
        for char in texto:
            elemento.send_keys(char)
            time.sleep(random.uniform(0.05, 0.15))
    
    def _extrair_noticias(self, html_content):
        """Extrai notícias do HTML usando BeautifulSoup."""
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
            except:
                continue
        
        return noticias
    
    def buscar(self, termo, data_inicio, data_fim):
        """
        Busca notícias no Google News com filtro de data.
        
        Args:
            termo: Termo de pesquisa (pode incluir aspas)
            data_inicio: Data inicial "MM/DD/YYYY"
            data_fim: Data final "MM/DD/YYYY"
        
        Returns:
            DataFrame com colunas: titulo, descricao, data
        """
        for tentativa in range(1, self.max_tentativas + 1):
            driver = None
            try:
                # Criar driver completamente novo a cada tentativa
                driver = self._configurar_driver()
                
                # Acessar Google
                time.sleep(random.uniform(3, 5))
                driver.get("https://www.google.com")
                time.sleep(random.uniform(3, 5))
                
                # Buscar termo
                search_box = driver.find_element(By.NAME, "q")
                self._simular_digitacao(search_box, termo)
                time.sleep(random.uniform(0.3, 0.8))
                search_box.send_keys(Keys.RETURN)
                time.sleep(random.uniform(2, 4))
                
                # Navegar para Notícias
                news_tab = WebDriverWait(driver, 15).until(
                    EC.element_to_be_clickable((By.LINK_TEXT, "Notícias"))
                )
                time.sleep(random.uniform(0.5, 1.5))
                news_tab.click()
                time.sleep(random.uniform(2, 4))
                
                # Abrir ferramentas
                tools_button = WebDriverWait(driver, 15).until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, "#hdtb-tls .R1QWuf"))
                )
                time.sleep(random.uniform(0.3, 0.8))
                tools_button.click()
                time.sleep(random.uniform(1, 2))
                
                # Abrir dropdown de data
                recent_buttons = WebDriverWait(driver, 15).until(
                    EC.presence_of_all_elements_located((By.XPATH, "//div[@class='mTpL7c XhWQv sjVJQd rNHry']"))
                )
                time.sleep(random.uniform(0.3, 0.7))
                recent_buttons[1].click()
                time.sleep(random.uniform(1, 2))
                
                # Selecionar intervalo personalizado
                custom_range = WebDriverWait(driver, 15).until(
                    EC.element_to_be_clickable((By.XPATH, "//div[@class='XhWQv sjVJQd rNHry' and contains(., 'Intervalo personalizado')]"))
                )
                time.sleep(random.uniform(0.3, 0.7))
                custom_range.click()
                time.sleep(random.uniform(1, 2))
                
                # Preencher data inicial
                start_date = WebDriverWait(driver, 15).until(
                    EC.presence_of_element_located((By.ID, "OouJcb"))
                )
                start_date.clear()
                time.sleep(random.uniform(0.2, 0.5))
                start_date.send_keys(data_inicio)
                time.sleep(random.uniform(0.5, 1))
                
                # Preencher data final
                end_date = driver.find_element(By.ID, "rzG2be")
                end_date.clear()
                time.sleep(random.uniform(0.2, 0.5))
                end_date.send_keys(data_fim)
                time.sleep(random.uniform(0.5, 1))
                
                # Aplicar filtro
                go_button = WebDriverWait(driver, 15).until(
                    EC.element_to_be_clickable((By.XPATH, "//g-button[@class='Ru1Ao BwGU8e fE5Rge']"))
                )
                time.sleep(random.uniform(0.3, 0.7))
                go_button.click()
                time.sleep(random.uniform(3, 5))
                
                # Extrair notícias
                noticias = self._extrair_noticias(driver.page_source)
                
                # Fechar driver imediatamente após sucesso
                try:
                    driver.quit()
                except:
                    pass
                driver = None
                
                # Sucesso - resetar contador de falhas
                self.falhas_consecutivas = 0
                self.buscas_desde_restart += 1
                
                # Pausa pós-sucesso para evitar detecção
                time.sleep(random.uniform(2, 4))
                
                return pd.DataFrame(noticias)
                
            except Exception as e:
                # Fechar driver em caso de erro
                if driver:
                    try:
                        driver.quit()
                    except:
                        pass
                    driver = None
                
                # Incrementar contador de falhas
                self.falhas_consecutivas += 1
                
                # Retry com backoff exponencial
                if tentativa < self.max_tentativas:
                    wait_time = random.uniform(5, 10) * tentativa
                    print(f"        ⚠️ Tentativa {tentativa} falhou. Aguardando {wait_time:.1f}s...")
                    time.sleep(wait_time)
                else:
                    raise e
        
        return pd.DataFrame()
    
    def precisa_restart(self, max_buscas=15):
        """
        Verifica se é necessário fazer restart preventivo.
        
        Args:
            max_buscas: Número máximo de buscas antes de restart
        
        Returns:
            True se precisa restart
        """
        return self.buscas_desde_restart >= max_buscas
    
    def resetar_contadores(self):
        """Reseta contadores de busca e falhas."""
        self.buscas_desde_restart = 0
        self.falhas_consecutivas = 0
    
    def tem_falhas_excessivas(self, limite=3):
        """
        Verifica se há muitas falhas consecutivas.
        
        Args:
            limite: Número de falhas consecutivas para considerar excessivo
        
        Returns:
            True se excedeu o limite
        """
        return self.falhas_consecutivas >= limite
