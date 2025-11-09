# RAG com LangChain e Azure OpenAI

Sistema de RAG (Retrieval-Augmented Generation) que gera parágrafos sobre pets usando LangChain, Azure OpenAI e ChromaDB.

## Estrutura do Projeto

```
├── src/
│   ├── rag_app.py          # Aplicação principal com RAG
│   └── vetorization.py     # Vetorização de documentos
├── data/
│   └── pets.txt            # Base de conhecimento sobre pets
├── .env                     # Credenciais Azure OpenAI
├── requirements.txt         # Dependências Python
└── README.md
```

## Configuração

### 1. Preparar Base de Conhecimento

Crie a pasta `data/` e adicione seus arquivos `.txt` com o conteúdo que será usado para RAG:

```bash
mkdir data
```

Adicione seus arquivos de texto na pasta `data/`. Exemplo: `data/pets.txt`, `data/investimentos.txt`, etc.

### 2. Instalar Dependências

```bash
pip install -r requirements.txt
```

### 3. Configurar Credenciais

Edite o arquivo `.env` com suas credenciais do Azure OpenAI:

```env
AZURE_OPENAI_ENDPOINT=https://your-resource-name.cognitiveservices.azure.com/
AZURE_OPENAI_API_VERSION=2025-01-01-preview
AZURE_OPENAI_API_KEY=your-api-key-here
AZURE_OPENAI_DEPLOYMENT_NAME=gpt-4o
```

## Uso

### 1. Vetorizar a Base de Conhecimento

Execute primeiro o script de vetorização para criar o banco ChromaDB a partir dos arquivos `.txt` na pasta `data/`:

```bash
python src/vetorization.py
```

Isso criará a pasta `chroma_db/` com os vetores.

### 2. Executar a Aplicação RAG

Execute a aplicação principal para gerar texto sobre pets:

```bash
python src/rag_app.py
```

## Como Funciona

1. **vetorization.py**: Carrega o arquivo `data/pets.txt`, divide em chunks e cria embeddings usando HuggingFace (all-MiniLM-L6-v2). Os vetores são armazenados no ChromaDB.

2. **rag_app.py**: Carrega o ChromaDB, recupera contexto relevante sobre pets e usa Azure OpenAI GPT-4o para gerar um parágrafo baseado no conhecimento vetorizado.

## Tecnologias

- **LangChain**: Framework para aplicações com LLMs
- **Azure OpenAI**: Modelo GPT-4o para geração de texto
- **ChromaDB**: Banco de dados vetorial
- **HuggingFace**: Embeddings locais (all-MiniLM-L6-v2)
