"""
Configurações do Pipeline ETL de Notícias.
"""

# Configurações de scraping
SCRAPING_CONFIG = {
    # Anti-detecção
    'user_agents': [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ],
    
    # Retry e timeouts
    'max_retries': 3,
    'page_load_timeout': 30,
    'wait_timeout': 15,
    
    # Delays (em segundos)
    'human_typing_delay': (0.05, 0.15),  # Entre caracteres
    'action_delay': (0.3, 0.8),  # Entre ações pequenas
    'navigation_delay': (2, 4),  # Entre navegações
    'search_delay': (5, 15),  # Entre buscas (evitar bloqueio)
    
    # Chrome options
    'headless': True,
    'window_size': (1920, 1080),
}

# Configurações de dados
DATA_CONFIG = {
    # Caminhos
    'search_terms_file': 'data/pesquisas.json',
    'database_path': 'data/market_data.db',
    'log_directory': 'data',
    
    # Coleta
    'default_months_back': 12,  # Número de meses retroativos
    'min_title_length': 10,  # Tamanho mínimo do título
    
    # Banco de dados
    'table_name': 'search',
    'batch_insert_size': 100,  # Número de registros por inserção em lote
}

# Configurações de logging
LOGGING_CONFIG = {
    'level': 'INFO',
    'format': '%(asctime)s | %(message)s',
    'date_format': '%Y-%m-%d %H:%M:%S',
    'encoding': 'utf-8',
    'log_filename_pattern': 'scraping_log_{timestamp}.log',
}

# Seletores CSS/XPath do Google News (atualizados em Nov 2025)
SELECTORS = {
    'search_box': {'by': 'name', 'value': 'q'},
    'news_tab': {'by': 'link_text', 'value': 'Notícias'},
    'tools_button': {'by': 'css', 'value': '#hdtb-tls .R1QWuf'},
    'date_dropdown': {'by': 'xpath', 'value': "//div[@class='mTpL7c XhWQv sjVJQd rNHry']"},
    'custom_range': {'by': 'xpath', 'value': "//div[@class='XhWQv sjVJQd rNHry' and contains(., 'Intervalo personalizado')]"},
    'start_date_input': {'by': 'id', 'value': 'OouJcb'},
    'end_date_input': {'by': 'id', 'value': 'rzG2be'},
    'go_button': {'by': 'xpath', 'value': "//g-button[@class='Ru1Ao BwGU8e fE5Rge']"},
    'news_container': {'class': 'SoAPf'},
    'news_title': {'class': 'n0jPhd ynAwRc MBeuO nDgy9d'},
    'news_description': {'class': 'GI74Re nDgy9d'},
    'news_date': {'attr': 'data-ts'},
}

# Configurações de validação
VALIDATION_CONFIG = {
    'required_fields': ['titulo'],
    'min_title_length': 10,
    'max_title_length': 500,
    'max_description_length': 2000,
}

# Estatísticas e monitoramento
MONITORING_CONFIG = {
    'log_progress_interval': 10,  # A cada quantas buscas exibir progresso detalhado
    'save_checkpoint_interval': 50,  # A cada quantas buscas salvar checkpoint
    'calculate_eta': True,  # Calcular tempo estimado de conclusão
}

# Categorias padrão (caso o JSON não seja encontrado)
DEFAULT_SEARCH_TERMS = {
    "termos_para_analise_de_sentimento_bolsa_brasileira": {
        "economia_geral": [
            "PIB Brasil",
            "inflação Brasil",
            "taxa Selic"
        ],
        "mercado_financeiro": [
            "Ibovespa",
            "B3",
            "ações Brasil"
        ]
    }
}
