# ETL de Dados da B3

Script para coleta automatizada de dados históricos de ações da Bolsa Brasileira (B3).

## 📋 Características

- **100 ações** das mais líquidas da B3
- **Período**: Últimos 4 meses (configurável)
- **Fonte**: Yahoo Finance via `yahooquery`
- **Saída**: SQLite (`data/stock_prices.db`)
- **Logging**: Completo em arquivo `.log`

## 🗂️ Estrutura do Banco

```sql
stock_prices (
    id INTEGER PRIMARY KEY,
    ticker TEXT NOT NULL,
    date DATE NOT NULL,
    open REAL,
    high REAL,
    low REAL,
    close REAL,
    volume INTEGER,
    adjclose REAL,
    data_coleta TIMESTAMP,
    UNIQUE(ticker, date)
)
```

## 🚀 Como usar

### 1. Via linha de comando

```bash
cd src/VectorDatabase
python b3_data_etl.py
```

### 2. Via import (personalizado)

```python
from src.VectorDatabase.b3_data_etl import executar_etl

# Executar ETL com parâmetros personalizados
executar_etl(periodo_meses=6, delay_entre_acoes=2)
```

### 3. Testar antes (notebook)

Execute as células 11 e 12 do `notebook.ipynb` para testar com 5 ações antes de rodar todas as 100.

## 📊 Setores cobertos

- Petróleo e Gás (5 ações)
- Mineração e Siderurgia (5 ações)
- Bancos (5 ações)
- Varejo e Consumo (10 ações)
- Alimentos e Bebidas (7 ações)
- Construção (7 ações)
- Energia Elétrica (10 ações)
- Telecomunicações (2 ações)
- Papel e Celulose (2 ações)
- Transporte e Logística (5 ações)
- Financeiro (4 ações)
- Saúde (5 ações)
- Tecnologia (3 ações)
- Educação (2 ações)
- Industrial (7 ações)
- Agronegócio (2 ações)
- Shoppings (3 ações)
- Diversos (5 ações)

**Total: ~100 ações**

## ⏱️ Tempo de execução

- Com delay de 1s: ~2 minutos
- Com delay de 2s: ~4 minutos

## 🔄 Próximos passos

Após executar o ETL, você pode:

1. **Vetorizar no ChromaDB** - Criar embeddings dos dados para RAG
2. **Análise técnica** - Calcular indicadores (RSI, MACD, Bollinger)
3. **Correlação com notícias** - Cruzar com dados de `market_data.db`
4. **Visualizações** - Gráficos de preços e volume

## 📝 Logs

Cada execução gera um log em `data/b3_etl_log_YYYYMMDD_HHMMSS.log` com:
- Progresso da coleta
- Erros e avisos
- Estatísticas finais

## 🛠️ Funções principais

- `criar_tabela_stock_prices()` - Cria estrutura do banco
- `coletar_dados_acao(ticker, periodo_meses)` - Coleta dados de 1 ação
- `salvar_em_sqlite(df, ticker)` - Salva DataFrame no banco
- `executar_etl(periodo_meses, delay)` - Executa ETL completo
- `verificar_dados()` - Mostra estatísticas dos dados coletados

## ⚠️ Observações

- Rate limiting: Delay de 1s entre ações é suficiente
- Duplicatas: Tratadas automaticamente (INSERT OR REPLACE)
- Finais de semana: Sem dados de pregão, é normal
