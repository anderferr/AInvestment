# 🚀 API Flask - Analista B3

Interface web para o Agente Conversacional B3 com RAG.

## 📋 Pré-requisitos

1. **Dados vetorizados**:
   ```bash
   # 1. Coletar dados B3
   cd src/VectorDatabase
   python b3_data_etl.py

   # 2. Vetorizar tudo
   cd ..
   python vetorization.py
   ```

2. **Variáveis de ambiente** (`.env`):
   ```env
   AZURE_OPENAI_ENDPOINT=https://sua-instancia.openai.azure.com/
   AZURE_OPENAI_API_KEY=sua_chave
   AZURE_OPENAI_API_VERSION=2024-02-15-preview
   AZURE_OPENAI_DEPLOYMENT_NAME=gpt-4o
   ```

3. **Instalar dependências**:
   ```bash
   pip install -r requirements_api.txt
   ```

## 🎮 Como Usar

### Iniciar servidor:
```bash
python app.py
```

### Acessar interface:
```
http://localhost:5000
```

## 🌐 Endpoints da API

### `POST /api/chat`
Conversar com o agente.

**Request:**
```json
{
  "message": "Como está PETR4 hoje?"
}
```

**Response:**
```json
{
  "response": "Baseado nos dados históricos...",
  "success": true
}
```

### `POST /api/clear`
Limpar histórico de conversa.

**Response:**
```json
{
  "message": "Histórico limpo com sucesso!",
  "success": true
}
```

### `GET /api/status`
Verificar status do sistema.

**Response:**
```json
{
  "status": "online",
  "historico_mensagens": 4,
  "max_historico": 20,
  "temperature": 0.7,
  "success": true
}
```

## 🎨 Recursos da Interface

- ✅ Chat interativo em tempo real
- ✅ Histórico de 20 mensagens mantido
- ✅ Indicador de digitação
- ✅ Design responsivo
- ✅ Sessões por usuário
- ✅ Status do sistema em tempo real
- ✅ Botão para limpar histórico

## 🔧 Configurações

### Porta customizada:
```python
# Em app.py
app.run(debug=True, host='0.0.0.0', port=8080)
```

### Modo produção:
```bash
# Usar gunicorn
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

## 📊 Perguntas Exemplo

- "Como está a PETR4 nos últimos meses?"
- "Qual sua previsão para VALE3 em 15/11/2025?"
- "Compare ITUB4 e BBDC4"
- "Tendência futura da Petrobras?"
- "Notícias que impactaram PETR4?"

## ⚠️ Notas Importantes

1. **Sessões**: Cada navegador tem seu próprio agente com histórico separado
2. **Custos**: Cada mensagem consome tokens do Azure OpenAI
3. **Performance**: Primeira resposta pode demorar (carregamento do modelo)
4. **Dados**: Certifique-se que `chroma_db_unified` existe antes de iniciar

## 🛠️ Troubleshooting

### Erro "ModuleNotFoundError":
```bash
pip install -r requirements_api.txt
```

### Erro "No such file or directory: chroma_db_unified":
```bash
cd src
python vetorization.py
```

### Porta 5000 em uso:
```python
# Alterar porta em app.py
app.run(port=8080)
```

## 🎯 Estrutura

```
acoes/
├── app.py                    # API Flask principal
├── templates/
│   └── index.html           # Interface web
├── src/
│   └── rag_app.py           # Agente conversacional
└── requirements_api.txt     # Dependências
```

---

**Desenvolvido com ❤️ usando Flask + LangChain + Azure OpenAI**
