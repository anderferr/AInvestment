# Pipeline ETL de Notícias - VectorDatabase/News

## 📋 Visão Geral

Este módulo implementa um pipeline ETL (Extract, Transform, Load) para coleta automatizada de notícias do Google News sobre o mercado financeiro brasileiro.

## 🏗️ Arquitetura

A estrutura segue o padrão ETL com separação clara de responsabilidades:

```
VectorDatabase/News/
├── Extract/                    # Extração de dados
│   ├── __init__.py
│   └── google_news_scraper.py  # Scraper com anti-detecção
├── Transform/                  # Transformação e validação
│   ├── __init__.py
│   └── news_transformer.py     # Limpeza e normalização
├── Load/                       # Persistência
│   ├── __init__.py
│   └── database_loader.py      # Operações SQLite
├── config.py                   # Configurações centralizadas
├── etl_pipeline.py            # Orquestrador do pipeline
└── __init__.py
```

## 🚀 Como Usar

### Uso Básico

```python
from VectorDatabase.News import NewsETLPipeline

# Criar pipeline com configurações padrão
pipeline = NewsETLPipeline(
    config_path="data/pesquisas.json",
    db_path="data/market_data.db",
    log_dir="data",
    max_retries=3
)

# Executar coleta de 12 meses
pipeline.run(num_months=12, delay_range=(5, 15))
```

### Execução Standalone

```bash
cd src/VectorDatabase/News
python etl_pipeline.py
```

### Uso dos Módulos Individuais

#### Extract - Scraping de Notícias

```python
from VectorDatabase.News.Extract import GoogleNewsScraper

scraper = GoogleNewsScraper(max_retries=3, headless=True)
df_noticias = scraper.buscar_noticias(
    termo="Ibovespa",
    data_inicio="01/01/2025",
    data_fim="01/31/2025"
)
```

#### Transform - Processamento de Dados

```python
from VectorDatabase.News.Transform import NewsTransformer

transformer = NewsTransformer()
dados_limpos = transformer.transform_news(
    df=df_noticias,
    termo="Ibovespa",
    categoria="mercado_financeiro",
    mes_inicio="01/01/2025",
    mes_fim="01/31/2025"
)
```

#### Load - Persistência no Banco

```python
from VectorDatabase.News.Load import DatabaseLoader

with DatabaseLoader("data/market_data.db") as db:
    rows = db.insert_news_batch(dados_limpos)
    stats = db.get_table_stats()
```

## ⚙️ Configurações

As configurações estão centralizadas em `config.py`:

### Principais Parâmetros

- **Scraping:**
  - `max_retries`: 3 tentativas por busca
  - `page_load_timeout`: 30 segundos
  - `headless`: Modo headless do Chrome

- **Anti-detecção:**
  - Múltiplos User Agents
  - Delays aleatórios entre ações
  - Simulação de digitação humana
  - Mascaramento de WebDriver

- **Coleta:**
  - `default_months_back`: 12 meses retroativos
  - `search_delay`: 5-15 segundos entre buscas
  - `min_title_length`: 10 caracteres mínimos

## 📊 Estrutura do Banco de Dados

Tabela: `search`

| Campo | Tipo | Descrição |
|-------|------|-----------|
| id | INTEGER | Chave primária |
| termo | TEXT | Termo pesquisado |
| categoria | TEXT | Categoria do termo |
| mes_inicio | TEXT | Data início (MM/DD/YYYY) |
| mes_fim | TEXT | Data fim (MM/DD/YYYY) |
| titulo | TEXT | Título da notícia |
| descricao | TEXT | Descrição/resumo |
| data_noticia | TEXT | Data da publicação |
| data_coleta | TIMESTAMP | Timestamp da coleta |

## 🔄 Fluxo de Execução

1. **Inicialização**
   - Carrega termos de `data/pesquisas.json`
   - Gera intervalos mensais
   - Conecta ao banco SQLite

2. **Extract**
   - Configura Chrome com anti-detecção
   - Acessa Google News
   - Aplica filtros de data
   - Extrai HTML com BeautifulSoup

3. **Transform**
   - Limpa e normaliza textos
   - Valida dados mínimos
   - Remove duplicatas
   - Adiciona metadados

4. **Load**
   - Insere em lote no SQLite
   - Registra timestamp
   - Calcula estatísticas

5. **Finalização**
   - Exibe relatório completo
   - Salva logs detalhados

## 📈 Monitoramento

### Logs

Logs salvos em: `data/scraping_log_YYYYMMDD_HHMMSS.log`

Formato:
```
2025-11-13 14:30:15 | 🚀 INICIANDO PIPELINE ETL DE NOTÍCIAS
2025-11-13 14:30:16 | 📅 Processando 12 meses
2025-11-13 14:30:17 | 🎯 Total de buscas planejadas: 240
2025-11-13 14:30:18 | 🔍 Processando: "Ibovespa"
2025-11-13 14:30:25 |   📆 Mês 1/12: 2025-01 | 📊 0.4% (1/240)
2025-11-13 14:30:30 |      ✅ 15 notícias salvas
```

### Estatísticas Finais

Ao término, o pipeline exibe:
- Total de termos processados
- Buscas realizadas (sucesso/falha)
- Total de notícias coletadas
- Média de notícias por busca
- Taxa de sucesso
- Estatísticas do banco

## 🛠️ Tratamento de Erros

### Retry Logic

- Tentativas com backoff exponencial
- Delays crescentes: 5s, 10s, 15s
- Cleanup automático do WebDriver
- Logs detalhados de erros

### Validações

- Verifica existência de `data/pesquisas.json`
- Valida estrutura JSON
- Garante criação de diretórios
- Valida dados antes de inserir

## 🔧 Requisitos

### Dependências Python

```
selenium
beautifulsoup4
pandas
python-dateutil
```

### Sistema

- Chrome/Chromium instalado
- ChromeDriver compatível
- SQLite3

## 📝 Formato do arquivo `pesquisas.json`

```json
{
  "termos_para_analise_de_sentimento_bolsa_brasileira": {
    "economia_geral": [
      "PIB Brasil",
      "inflação Brasil",
      "'taxa Selic'"
    ],
    "mercado_financeiro": [
      "Ibovespa",
      "B3",
      "ações Brasil"
    ]
  }
}
```

**Nota:** Termos entre aspas simples (`'termo'`) são convertidos para aspas duplas (`"termo"`) para busca exata no Google.

## 🎯 Integração com Vetorização

Os dados coletados por este pipeline alimentam o sistema de vetorização:

```python
# Em vetorization.py
def carregar_noticias():
    conn = sqlite3.connect("../data/market_data.db")
    df = pd.read_sql_query("""
        SELECT titulo, descricao, data_noticia 
        FROM search
    """, conn)
    return df
```

## 📊 Performance

### Estimativas

- **Por busca:** ~10-15 segundos
- **240 buscas (12 meses):** ~40-60 minutos
- **Taxa de sucesso:** ~85-95%
- **Notícias por busca:** 10-20 (média)

### Otimizações

- Inserção em lote no banco
- Reutilização de conexões
- Cache de configurações
- Delays inteligentes

## 🚨 Troubleshooting

### Problema: ChromeDriver não encontrado
**Solução:** Instale ChromeDriver compatível com sua versão do Chrome

### Problema: Bloqueio pelo Google
**Solução:** Aumente os delays em `config.py` (`search_delay`)

### Problema: Seletores CSS não funcionam
**Solução:** Atualize os seletores em `config.py` > `SELECTORS`

### Problema: Timeout nas buscas
**Solução:** Aumente `page_load_timeout` em `config.py`

## 📚 Referências

- [Selenium Documentation](https://selenium-python.readthedocs.io/)
- [BeautifulSoup Documentation](https://www.crummy.com/software/BeautifulSoup/bs4/doc/)
- [Google News Search](https://news.google.com/)

## 🔄 Changelog

### v1.0.0 (2025-11-13)
- ✅ Implementação inicial do pipeline ETL
- ✅ Separação em Extract/Transform/Load
- ✅ Anti-detecção avançada
- ✅ Logging detalhado
- ✅ Retry logic com backoff exponencial
- ✅ Validações e tratamento de erros
