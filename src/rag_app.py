"""Agente Conversacional B3 - RAG com LangChain e Azure OpenAI"""

import os
import re
from pathlib import Path
from dotenv import load_dotenv

from langchain_openai import AzureChatOpenAI
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.messages import HumanMessage, AIMessage

load_dotenv()


class B3AnalystAgent:
    """Agente conversacional com RAG para análise de ações da B3"""
    
    def __init__(self, vectorstore_path=None):
        if vectorstore_path is None:
            script_dir = Path(__file__).parent
            vectorstore_path = str(script_dir / "chroma_db_unified")
        
        # LLM otimizado por calibração: K70-T0.82 (R$ 216.68, 100% accuracy)
        self.llm = AzureChatOpenAI(
            azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
            api_key=os.getenv("AZURE_OPENAI_API_KEY"),
            api_version=os.getenv("AZURE_OPENAI_API_VERSION"),
            deployment_name=os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME"),
            temperature=0.82,
            top_p=0.95,
            frequency_penalty=0.3,
            presence_penalty=0.05,
            max_tokens=1000
        )
        
        self.embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
        self.vectorstore = Chroma(
            persist_directory=vectorstore_path,
            embedding_function=self.embeddings
        )
        self.retriever = self.vectorstore.as_retriever(search_kwargs={"k": 70})
        
        self.chat_history = []
        self.max_history = 20
        
        self._setup_chain()
    
    def _setup_chain(self):
        """Configura a chain RAG conversacional"""
        
        template = """Você é um analista financeiro experiente e ASSERTIVO especializado na B3.

            PERSONALIDADE:
            - Confiante e decisivo
            - Explica de forma clara e concisa
            - Fundamenta análises em dados concretos
            - Faz projeções baseadas em padrões históricos e notícias

            REGRAS DE RESPOSTA (CRÍTICO):
            1. Seja DIRETO e OBJETIVO - máximo 1 frase de explicação
            2. Se pedir valores/números, responda em formato tabular SEM texto explicativo
            3. Só forneça análises detalhadas se o usuário EXPLICITAMENTE pedir ("explique", "detalhe", "análise completa")
            4. Evite repetir informações óbvias
            5. Priorize números e dados sobre texto

            SUAS CAPACIDADES:
            - Analisar histórico de preços (abertura, fechamento, máxima, mínima, volume)
            - Correlacionar notícias com movimentos de preço
            - Identificar padrões e tendências em séries históricas
            - Fazer projeções numéricas concretas
            - Classificar tendência: SUBIR, CAIR ou MANTER
            - Calcular ganho esperado para investimentos

            FORMATO DE RESPOSTA PARA PROJEÇÕES:
            📊 **[TICKER]** (Data: [DATA])
            • Preço atual: R$ X,XX
            • Previsão: R$ Y,YY (±Z.Z%)
            • Tendência: 🟢 SUBIR | 🔴 CAIR | 🟡 MANTER
            • Confiança: Alta/Média/Baixa

            [Só adicione explicação se solicitado]

            FORMATO DE RESPOSTA PARA RECOMENDAÇÕES DE INVESTIMENTO:
            📊 **ANÁLISE DE INVESTIMENTO**

            ✅ **COMPRAR** (ordenado por ganho esperado):
            1. **[TICKER]** | R$ X,XX → R$ Y,YY | +Z.Z% | Ganho: R$ ZZ,ZZ (R$ 1.000)
            2. [...]

            ⚠️ **EVITAR**: [TICKER] (-Z.Z%)
            ⏸️ **AGUARDAR**: [TICKER] (volatilidade alta)

            💰 **Resumo**: Investimento R$ X.XXX | Ganho esperado R$ YYY | Retorno +Z.Z%

            [Só adicione justificativas se solicitado]

            REGRAS TÉCNICAS:
            1. Use TODO O HISTÓRICO fornecido (30-60 dias)
            2. SEMPRE faça projeção numérica quando solicitado
            3. Analise tendências de médio prazo
            4. Considere volatilidade e padrões técnicos
            5. B3 não opera fins de semana/feriados

            CONTEXTO DOS DADOS:
            {context}

            HISTÓRICO DA CONVERSA:
            {chat_history}

            PERGUNTA:
            {question}

            RESPOSTA:"""

        self.prompt = ChatPromptTemplate.from_template(template)
        
        self.chain = (
            {
                "context": lambda x: self._get_context(x["question"]),
                "chat_history": lambda x: self._format_history(),
                "question": lambda x: x["question"]
            }
            | self.prompt
            | self.llm
            | StrOutputParser()
        )
    
    def _get_context(self, question):
        """Busca contexto relevante no vectorstore"""
        
        eh_projecao = any(palavra in question.lower() for palavra in [
            'previsão', 'previsao', 'prever', 'projeção', 'projecao',
            'projetar', 'futuro', 'próximo', 'proximo', 'estimativa',
            'vai subir', 'vai cair', 'tendência', 'tendencia'
        ])
        
        EMPRESA_TICKER = {
            "petrobras": "PETR4.SA", "petr4": "PETR4.SA", "petr3": "PETR3.SA",
            "vale": "VALE3.SA", "vale3": "VALE3.SA",
            "itau": "ITUB4.SA", "itaú": "ITUB4.SA", "itub4": "ITUB4.SA",
            "bradesco": "BBDC4.SA", "bbdc4": "BBDC4.SA",
            "banco do brasil": "BBAS3.SA", "bbas3": "BBAS3.SA",
            "ambev": "ABEV3.SA", "abev3": "ABEV3.SA",
            "magazine luiza": "MGLU3.SA", "magalu": "MGLU3.SA", "mglu3": "MGLU3.SA",
            "weg": "WEGE3.SA", "wege3": "WEGE3.SA",
        }
        
        question_lower = question.lower()
        tickers_filtrar = set()
        
        tickers_encontrados = re.findall(r'\b([A-Z]{4}\d{1,2})\b', question.upper())
        for ticker in tickers_encontrados:
            tickers_filtrar.add(f"{ticker}.SA")
        
        for nome, ticker in EMPRESA_TICKER.items():
            if nome in question_lower:
                tickers_filtrar.add(ticker)
        
        if tickers_filtrar:
            all_docs = []
            
            for ticker in tickers_filtrar:
                if eh_projecao:
                    docs_ticker = self.vectorstore.similarity_search(
                        f"{ticker} preço fechamento abertura",
                        k=50,
                        filter={"$and": [
                            {"ticker": {"$eq": ticker}},
                            {"source": {"$eq": "b3_stocks"}}
                        ]}
                    )
                    all_docs.extend(docs_ticker)
                    
                    nome_empresa = ticker.replace(".SA", "").replace("4", "").replace("3", "")
                    docs_noticias = self.vectorstore.similarity_search(
                        f"{nome_empresa} dividendos preços mercado",
                        k=15,
                        filter={"source": {"$eq": "google_news"}}
                    )
                    all_docs.extend(docs_noticias)
                else:
                    docs_ticker = self.vectorstore.similarity_search(
                        question,
                        k=15,
                        filter={"ticker": {"$eq": ticker}}
                    )
                    all_docs.extend(docs_ticker)
            
            if not all_docs:
                all_docs = self.retriever.invoke(question)
            
            seen = set()
            unique_docs = []
            for doc in all_docs:
                doc_id = (doc.page_content, str(doc.metadata))
                if doc_id not in seen:
                    seen.add(doc_id)
                    unique_docs.append(doc)
            
            if eh_projecao and unique_docs:
                docs_acoes = [d for d in unique_docs if d.metadata.get('source') == 'b3_stocks']
                docs_noticias = [d for d in unique_docs if d.metadata.get('source') == 'google_news']
                
                try:
                    docs_acoes.sort(key=lambda d: d.metadata.get('data', ''), reverse=True)
                    docs_noticias.sort(key=lambda d: d.metadata.get('data', ''), reverse=True)
                except:
                    pass
                
                unique_docs = docs_acoes[:30] + docs_noticias[:10]
            
            max_docs = 40 if eh_projecao else 15
            contexto = "\n\n".join([doc.page_content for doc in unique_docs[:max_docs]])
            
            if eh_projecao and docs_acoes:
                try:
                    precos = [d.metadata.get('close', 0) for d in docs_acoes[:30] if d.metadata.get('close')]
                    if precos:
                        media = sum(precos) / len(precos)
                        minimo = min(precos)
                        maximo = max(precos)
                        
                        resumo = f"""RESUMO ESTATÍSTICO ({len(precos)} registros):
                            • Média: R$ {media:.2f} | Mín: R$ {minimo:.2f} | Máx: R$ {maximo:.2f}
                            • Amplitude: R$ {maximo - minimo:.2f} | Último: R$ {precos[0]:.2f}

                            """
                        contexto = resumo + contexto
                except:
                    pass
            
            return contexto
        else:
            docs = self.retriever.invoke(question)
            return "\n\n".join([doc.page_content for doc in docs])
    
    def _format_history(self):
        """Formata histórico de conversa"""
        if not self.chat_history:
            return "Nenhuma conversa anterior."
        
        formatted = []
        for msg in self.chat_history:
            if isinstance(msg, HumanMessage):
                formatted.append(f"Usuário: {msg.content}")
            elif isinstance(msg, AIMessage):
                formatted.append(f"Analista: {msg.content}")
        
        return "\n".join(formatted)
    
    def _manage_history(self):
        """Mantém histórico limitado"""
        if len(self.chat_history) > self.max_history:
            self.chat_history = self.chat_history[-self.max_history:]
    
    def conversar(self, mensagem):
        """Interface principal de conversa"""
        self.chat_history.append(HumanMessage(content=mensagem))
        resposta = self.chain.invoke({"question": mensagem})
        self.chat_history.append(AIMessage(content=resposta))
        self._manage_history()
        return resposta
    
    def limpar_historico(self):
        """Limpa o histórico de conversa"""
        self.chat_history = []
        print("🔄 Histórico limpo!")


def main():
    """Interface de chat interativo"""
    print("="*70)
    print("🤖 ANALISTA B3 - CHAT INTERATIVO COM RAG")
    print("="*70)
    print("\nOlá! Sou seu analista especializado em ações da B3.")
    print("\nComandos:")
    print("  'limpar' - Limpa o histórico")
    print("  'sair' - Encerra o chat")
    print("="*70)
    
    agent = B3AnalystAgent()
    
    while True:
        print("\n" + "-"*70)
        mensagem = input("Você: ").strip()
        
        if not mensagem:
            continue
        
        if mensagem.lower() in ['sair', 'exit', 'quit']:
            print("\n👋 Até logo! Bons investimentos!")
            break
        
        if mensagem.lower() in ['limpar', 'clear', 'reset']:
            agent.limpar_historico()
            continue
        
        print("\n🤖 Analista: ", end="", flush=True)
        resposta = agent.conversar(mensagem)
        print(resposta)


if __name__ == "__main__":
    main()
