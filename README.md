# 📈 AInvestment - Agente B3 com RAG

Sistema completo de análise de ações da B3 usando RAG (Retrieval-Augmented Generation) com LangChain e Azure OpenAI.

## ✨ Características

- 🤖 **Agente conversacional** com interface natural de chat
- 📊 **Dados reais**: 100 ações da B3 + notícias do Google News
- 🧠 **RAG (Retrieval-Augmented Generation)**: Análises fundamentadas em dados
- 💬 **Histórico inteligente**: Mantém contexto das últimas 20 mensagens
- 🏗️ **Arquitetura limpa**: Código compacto e seguindo melhores práticas

## 🚀 Quick Start

### 1. Instalar dependências

```bash
pip install -r requirements.txt
```

### 2. Configurar Azure OpenAI (`.env`)

```env
AZURE_OPENAI_ENDPOINT=https://sua-instancia.openai.azure.com/
AZURE_OPENAI_API_KEY=sua_chave_api
AZURE_OPENAI_API_VERSION=2024-02-15-preview
AZURE_OPENAI_DEPLOYMENT_NAME=gpt-4o
```

### 3. Executar ETL (coleta de dados)

**Google News** (já configurado):
```bash
cd src
python etl_pipeline.py
```

**Ações da B3** (~2 minutos):
```bash
cd src/VectorDatabase
python b3_data_etl.py
```

### 4. Vetorizar dados (~2-5 minutos)

```bash
cd src
python vetorization.py
```

### 5. Conversar com o agente 🎉

```bash
python rag_app.py

```

## 💬 Exemplo de Uso

```
🤖 ANALISTA B3 - CHAT INTERATIVO COM RAG
======================================================================

Você: Como está a PETR4 nos últimos meses?
🤖 Analista: [Análise detalhada com dados históricos...]

Você: E comparado com VALE3?
🤖 Analista: [Usa o contexto da pergunta anterior...]

Comandos: 'limpar' (reset) | 'sair' (fechar)
```

## 📂 Estrutura do Projeto

```
acoes/
├── src/
│   ├── rag_app.py              # 🎯 AGENTE PRINCIPAL (chat interativo)
│   ├── etl_pipeline.py         # ETL Google News
│   ├── vetorization.py         # Vetorização unificada (news + stocks)
│   └── VectorDatabase/
│       └── b3_data_etl.py      # ETL B3 (100 ações, 4 meses)
├── data/
│   ├── market_data.db          # Notícias (SQLite)
│   └── stock_prices.db         # Preços históricos (SQLite)
├── chroma_db_unified/          # Vectorstore unificado
├── .env                        # Configurações Azure OpenAI
└── README.md
```

## 🧠 Arquitetura Técnica

### Stack
- **LangChain**: Orquestração RAG
- **Azure OpenAI GPT-4o**: LLM (temperature 0.4)
- **ChromaDB**: Vectorstore
- **HuggingFace**: Embeddings (all-MiniLM-L6-v2)
- **yahooquery**: Dados B3
- **SQLite**: Storage persistente

### Fluxo RAG
```
Usuário → Pergunta
    ↓
[Busca Vectorstore] (top 8 docs)
    ↓
Contexto: Preços + Notícias + Histórico 20 msgs
    ↓
[GPT-4o]
    ↓
Resposta → Usuário (histórico atualizado)
```

## 📊 Dados Disponíveis

### Ações B3 (100 empresas)
- **Setores**: Petróleo, Mineração, Bancos, Varejo, Energia, Telecom
- **Período**: Últimos 4 meses
- **Métricas**: Open, High, Low, Close, Volume
- **Exemplos**: PETR4, VALE3, ITUB4, BBDC4, MGLU3, WEGE3

### Notícias (Google News)
- **Keywords**: Petrobras, Vale, Itaú, Bradesco, etc.
- **Atualização**: Via etl_pipeline.py

## 🎯 Capacidades

### Análises
- "Como está PETR4 nos últimos 3 meses?"
- "VALE3 está em alta ou baixa?"

### Comparações
- "Compare PETR4 e VALE3"
- "Bancos ou mineração: qual foi melhor?"

### Projeções
- "Tendência de PETR4 para curto prazo?"
- "Vale investir em WEGE3 agora?"

### Correlações
- "Notícias que impactaram PETR4?"
- "Queda de VALE3 tem relação com notícias?"

## 🔧 Uso Programático

```python
from rag_app import B3AnalystAgent

agent = B3AnalystAgent()

# Conversar (contexto mantido automaticamente)
resposta = agent.conversar("Como está PETR4?")
resposta = agent.conversar("E comparado com VALE3?")

# Limpar histórico
agent.limpar_historico()
```

## ⚙️ Configurações Avançadas

```python
# Histórico (padrão: 20 mensagens)
agent.max_history = 30

# Retriever (padrão: 8 documentos)
agent.retriever = agent.vectorstore.as_retriever(
    search_kwargs={"k": 12}
)

# Temperature (padrão: 0.4)
agent.llm.temperature = 0.5
```

## ⚠️ Avisos

1. **Não é aconselhamento financeiro** - Apenas educacional
2. **Projeções são estimativas** - Mercado é imprevisível
3. **Atualize dados regularmente** - Execute ETLs periodicamente
4. **Monitore custos Azure** - OpenAI tem custos associados

## 📝 Manutenção

### Atualizar dados
```bash
# Notícias
cd src && python etl_pipeline.py

# Ações B3
cd src/VectorDatabase && python b3_data_etl.py

# Re-vetorizar
cd src && python vetorization.py
```

### Verificar dados
```bash
```

---

**Desenvolvido com ❤️ usando LangChain e Azure OpenAI**

