"""
Calibração baseada em GANHO REAL de investimentos
Mede a qualidade das recomendações: quanto ganharia seguindo as previsões?

LÓGICA CORRETA:
1. Buscar histórico ATÉ data N-1 (esconder último dia do modelo)
2. Buscar preço REAL do dia N (para comparação)
3. Modelo prevê dia N SEM VER o preço
4. Comparar previsão com preço REAL do dia N
5. Calcular ganho/perda seguindo recomendação
"""

import os
import sqlite3
import json
from pathlib import Path
from datetime import datetime, timedelta
import time
import re
from dotenv import load_dotenv

from langchain_openai import AzureChatOpenAI
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings

load_dotenv()

# ============================================================================
# CONFIGURAÇÕES
# ============================================================================

# Ações para testar (12 ações focadas)
ACOES_TESTE = [
    'VALE3.SA', 'EMBR3.SA', 'GGBR4.SA',  # Grupo A - precisas
    'ITUB4.SA', 'BBAS3.SA', 'WEGE3.SA', 'TOTS3.SA',  # Grupo B - médias
    'PETR4.SA', 'MGLU3.SA', 'PRIO3.SA',  # Grupo C - problemáticas
    'BBDC4.SA', 'RADL3.SA'  # Grupo D - controle
]

CAPITAL_POR_ACAO = 1000.0  # R$ 1.000 por ação
THRESHOLD_COMPRA = 0.5  # Só comprar se variação esperada > 0.5%
TIMEOUT_ENTRE_CHAMADAS = 20  # segundos entre rodadas

# ============================================================================
# FASE 7: BUSCA DO MÁXIMO ABSOLUTO - ULTRA AGRESSIVO
# ============================================================================
# ANÁLISE FASE 5 (15 configs):
# 🏆 1º K70-T0.82 = R$ 223.33 (+2.79%, 8 compras, 100% acerto) ⚡ RECORDE!
# 🥈 2º K60-T0.80 = R$ 219.00 (+2.74%, 8 compras, 100% acerto)
# 🥉 3º K70-T0.76 = R$ 183.27 (+2.62%, 7 compras, 100% acerto)
#
# BREAKTHROUGH: T=0.82 DOMINOU!
# - Temperature MAIOR = mais compras = mais ganho total
# - K70-T0.82 comprou 8 ações (vs 5 antes)
# - 100% acerto em TODAS as compras
#
# NOVA ESTRATÉGIA RADICAL:
# 1. Testar T=0.83-0.87 (ainda mais agressivo!)
# 2. Combinar com K=60-75 (zona comprovada)
# 3. Ajustar threshold para capturar ainda mais oportunidades
# 4. Objetivo: >R$ 230 (superar K70-T0.82)
# ============================================================================

CONFIGS_TESTE = [
    # 🏆 Campeão atual (reproduzir)
    {"nome": "K70-T0.82-Campeao", "k_historico": 70, "temperature": 0.82, "top_p": 0.95, "frequency_penalty": 0.30, "presence_penalty": 0.05, "max_tokens": 1000},
    
    # 🔥 ULTRA AGRESSIVO: T=0.83-0.87 (hipótese: mais compras = mais ganho)
    {"nome": "K70-T0.83", "k_historico": 70, "temperature": 0.83, "top_p": 0.95, "frequency_penalty": 0.30, "presence_penalty": 0.05, "max_tokens": 1000},
    {"nome": "K70-T0.84", "k_historico": 70, "temperature": 0.84, "top_p": 0.95, "frequency_penalty": 0.30, "presence_penalty": 0.05, "max_tokens": 1000},
    {"nome": "K70-T0.85", "k_historico": 70, "temperature": 0.85, "top_p": 0.95, "frequency_penalty": 0.30, "presence_penalty": 0.05, "max_tokens": 1000},
    {"nome": "K70-T0.87", "k_historico": 70, "temperature": 0.87, "top_p": 0.95, "frequency_penalty": 0.30, "presence_penalty": 0.05, "max_tokens": 1000},
    
    # 💎 Combinar K ideal com T agressivas (K60-65 × T=0.82-0.85)
    {"nome": "K60-T0.82", "k_historico": 60, "temperature": 0.82, "top_p": 0.95, "frequency_penalty": 0.30, "presence_penalty": 0.05, "max_tokens": 1000},
    {"nome": "K60-T0.84", "k_historico": 60, "temperature": 0.84, "top_p": 0.95, "frequency_penalty": 0.30, "presence_penalty": 0.05, "max_tokens": 1000},
    {"nome": "K65-T0.82", "k_historico": 65, "temperature": 0.82, "top_p": 0.95, "frequency_penalty": 0.30, "presence_penalty": 0.05, "max_tokens": 1000},
    {"nome": "K65-T0.84", "k_historico": 65, "temperature": 0.84, "top_p": 0.95, "frequency_penalty": 0.30, "presence_penalty": 0.05, "max_tokens": 1000},
    
    # 🎯 Golden Zone (K=68-72 × T=0.82-0.84)
    {"nome": "K68-T0.82", "k_historico": 68, "temperature": 0.82, "top_p": 0.95, "frequency_penalty": 0.30, "presence_penalty": 0.05, "max_tokens": 1000},
    {"nome": "K68-T0.83", "k_historico": 68, "temperature": 0.83, "top_p": 0.95, "frequency_penalty": 0.30, "presence_penalty": 0.05, "max_tokens": 1000},
    {"nome": "K72-T0.82", "k_historico": 72, "temperature": 0.82, "top_p": 0.95, "frequency_penalty": 0.30, "presence_penalty": 0.05, "max_tokens": 1000},
    
    # 🚀 Máximo Agressivo (K baixo + T muito alta)
    {"nome": "K60-T0.85", "k_historico": 60, "temperature": 0.85, "top_p": 0.95, "frequency_penalty": 0.28, "presence_penalty": 0.05, "max_tokens": 1000},
    {"nome": "K65-T0.85", "k_historico": 65, "temperature": 0.85, "top_p": 0.95, "frequency_penalty": 0.28, "presence_penalty": 0.05, "max_tokens": 1000},
    
    # 🔧 Ajuste fino de penalties (reduzir para ser mais confiante)
    {"nome": "K70-T0.84-Freq0.25", "k_historico": 70, "temperature": 0.84, "top_p": 0.95, "frequency_penalty": 0.25, "presence_penalty": 0.05, "max_tokens": 1000},
]

# ============================================================================
# FUNÇÕES
# ============================================================================

def obter_dados_teste(ticker):
    """
    Busca dados para teste:
    - Penúltimo preço (dia N-1): preço base para previsão
    - Último preço (dia N): preço real futuro para comparação
    
    Retorna: {'preco_base': float, 'data_base': str, 'preco_futuro': float, 'data_futuro': str}
    """
    script_dir = Path(__file__).parent
    db_path = str(script_dir.parent / "data" / "stock_prices.db")
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    query = """
    SELECT date, close
    FROM stock_prices
    WHERE ticker = ?
    ORDER BY date DESC
    LIMIT 2
    """
    
    cursor.execute(query, (ticker,))
    rows = cursor.fetchall()
    conn.close()
    
    if len(rows) < 2:
        return None
    
    # rows[0] = mais recente (dia N - futuro)
    # rows[1] = penúltimo (dia N-1 - base)
    return {
        'preco_base': float(rows[1][1]),      # Preço que modelo conhece
        'data_base': rows[1][0],               # Data base
        'preco_futuro': float(rows[0][1]),    # Preço real futuro
        'data_futuro': rows[0][0]              # Data futura
    }


def obter_historico_ate_data(vectorstore, ticker, data_limite, k=100):
    """
    Busca histórico ATÉ uma data específica (excluindo dias posteriores)
    Isso simula o modelo fazendo previsão SEM VER o futuro
    """
    docs = vectorstore.similarity_search(
        f"{ticker} preço fechamento",
        k=k * 2,  # Buscar mais para compensar filtro
        filter={"$and": [
            {"ticker": {"$eq": ticker}},
            {"source": {"$eq": "b3_stocks"}}
        ]}
    )
    
    if not docs:
        docs = vectorstore.similarity_search(
            f"{ticker} preço",
            k=k * 2
        )
    
    # Filtrar apenas documentos ATÉ data_limite
    docs_filtrados = []
    for doc in docs:
        # Extrair data do metadata ou content
        data_doc = doc.metadata.get('data', '')
        if not data_doc:
            # Tentar extrair do conteúdo
            match = re.search(r'(\d{4}-\d{2}-\d{2})', doc.page_content)
            if match:
                data_doc = match.group(1)
        
        # Incluir apenas se for anterior à data_limite
        if data_doc and data_doc <= data_limite:
            docs_filtrados.append(doc)
    
    # Ordenar por data
    try:
        docs_filtrados.sort(key=lambda d: d.metadata.get('data', '') or re.search(r'(\d{4}-\d{2}-\d{2})', d.page_content).group(1) if re.search(r'(\d{4}-\d{2}-\d{2})', d.page_content) else '', reverse=True)
    except:
        pass
    
    # Retornar k documentos
    return docs_filtrados[:k]


def fazer_previsao(llm, ticker, preco_base, data_base, historico):
    """Faz previsão e classifica tendência"""
    
    contexto = "\n".join([doc.page_content for doc in historico[:50]])
    
    prompt = f"""Você é um analista quantitativo. Analise o histórico e faça uma previsão.

AÇÃO: {ticker}
DATA BASE: {data_base}
PREÇO BASE: R$ {preco_base:.2f}

HISTÓRICO (últimos registros até {data_base}):
{contexto}

TAREFA:
Analise TODO o histórico ATÉ {data_base} e preveja o preço para o PRÓXIMO dia útil.

RESPONDA EXATAMENTE NO FORMATO:
PRECO_PREVISTO: [valor numérico XX.XX]
VARIACAO: [+X.X ou -X.X]
TENDENCIA: [SUBIR | CAIR | MANTER]
CONFIANCA: [ALTA | MEDIA | BAIXA]

CRITÉRIOS:
- SUBIR: variação > +0.5%
- CAIR: variação < -0.5%
- MANTER: entre -0.5% e +0.5%

RESPOSTA:"""

    try:
        resposta = llm.invoke(prompt).content
        return resposta
    except Exception as e:
        print(f"   ❌ Erro na previsão: {e}")
        return None


def extrair_previsao(resposta, preco_atual):
    """Extrai informações da resposta do LLM (parser flexível)"""
    
    if not resposta:
        return None
    
    # Tentar extrair preço previsto (múltiplos formatos)
    preco_previsto = None
    
    # Formato padrão: PRECO_PREVISTO: XX.XX
    match_preco = re.search(r'PRECO_PREVISTO:\s*R?\$?\s*([\d,\.]+)', resposta, re.IGNORECASE)
    if match_preco:
        try:
            preco_str = match_preco.group(1).replace(',', '.')
            preco_previsto = float(preco_str)
        except:
            pass
    
    # Formato alternativo: "preço previsto de R$ XX.XX" ou "prevejo R$ XX.XX"
    if not preco_previsto:
        match_alt = re.search(r'(?:preço\s+(?:previsto|estimado)|previ[sj]ão|prevejo)\s+(?:de\s+|em\s+)?R?\$?\s*([\d,\.]+)', resposta, re.IGNORECASE)
        if match_alt:
            try:
                preco_str = match_alt.group(1).replace(',', '.')
                preco_previsto = float(preco_str)
            except:
                pass
    
    # Formato numérico próximo ao preço atual (buscar número similar)
    if not preco_previsto:
        # Procurar todos os números no texto
        numeros = re.findall(r'\b(\d{1,3}[.,]\d{2})\b', resposta)
        for num_str in numeros:
            try:
                num = float(num_str.replace(',', '.'))
                # Aceitar se estiver entre 50% e 150% do preço atual (margem razoável)
                if preco_atual * 0.5 <= num <= preco_atual * 1.5:
                    preco_previsto = num
                    break
            except:
                continue
    
    if not preco_previsto:
        return None
    
    # Variação
    variacao = ((preco_previsto - preco_atual) / preco_atual) * 100
    
    # Tendência (tentar extrair, ou inferir da variação)
    tendencia = None
    match_tendencia = re.search(r'TENDENCIA:\s*(SUBIR|CAIR|MANTER)', resposta, re.IGNORECASE)
    if match_tendencia:
        tendencia = match_tendencia.group(1).upper()
    else:
        # Inferir da variação
        if variacao > 0.5:
            tendencia = 'SUBIR'
        elif variacao < -0.5:
            tendencia = 'CAIR'
        else:
            tendencia = 'MANTER'
    
    # Confiança (tentar extrair ou usar padrão)
    match_confianca = re.search(r'CONFIANCA:\s*(ALTA|MEDIA|BAIXA)', resposta, re.IGNORECASE)
    if match_confianca:
        confianca = match_confianca.group(1).upper()
    else:
        # Inferir da força da variação
        if abs(variacao) > 2.0:
            confianca = 'ALTA'
        elif abs(variacao) > 0.8:
            confianca = 'MEDIA'
        else:
            confianca = 'BAIXA'
    
    return {
        'preco_previsto': preco_previsto,
        'variacao': variacao,
        'tendencia': tendencia,
        'confianca': confianca
    }


def calcular_ganho_investimento(previsoes, precos_reais, capital_por_acao, threshold_compra):
    """
    Calcula ganho REAL seguindo as recomendações
    
    Estratégia:
    - Compra apenas ações com previsão SUBIR e variação > threshold
    - Calcula ganho real baseado no preço que realmente aconteceu
    """
    
    ganho_total = 0.0
    investimento_total = 0.0
    acoes_compradas = []
    acoes_ignoradas = []
    
    for ticker, prev in previsoes.items():
        if ticker not in precos_reais:
            continue
        
        preco_atual = prev['preco_atual']
        preco_previsto = prev['preco_previsto']
        preco_real = precos_reais[ticker]
        variacao_esperada = prev['variacao']
        tendencia = prev['tendencia']
        
        # DECISÃO DE COMPRA: só comprar se previu SUBIR com variação > threshold
        if tendencia == 'SUBIR' and variacao_esperada >= threshold_compra:
            # COMPROU!
            investimento_total += capital_por_acao
            
            # Calcular ganho REAL
            variacao_real = ((preco_real - preco_atual) / preco_atual) * 100
            ganho_real = capital_por_acao * (variacao_real / 100)
            ganho_total += ganho_real
            
            acoes_compradas.append({
                'ticker': ticker,
                'preco_atual': preco_atual,
                'preco_previsto': preco_previsto,
                'preco_real': preco_real,
                'variacao_esperada': variacao_esperada,
                'variacao_real': variacao_real,
                'ganho_real': ganho_real,
                'acertou_direcao': variacao_real > 0
            })
        else:
            # NÃO COMPROU
            variacao_real = ((preco_real - preco_atual) / preco_atual) * 100
            ganho_perdido = capital_por_acao * (variacao_real / 100) if variacao_real > 0 else 0
            
            acoes_ignoradas.append({
                'ticker': ticker,
                'preco_atual': preco_atual,
                'preco_real': preco_real,
                'variacao_real': variacao_real,
                'ganho_perdido': ganho_perdido,
                'razao': f"{tendencia} ({variacao_esperada:+.2f}%)"
            })
    
    # Métricas
    n_compradas = len(acoes_compradas)
    n_acertos = sum(1 for a in acoes_compradas if a['acertou_direcao'])
    taxa_acerto = (n_acertos / n_compradas * 100) if n_compradas > 0 else 0
    
    retorno_percentual = (ganho_total / investimento_total * 100) if investimento_total > 0 else 0
    
    # Calcular oportunidades perdidas (ações que subiram mas não compramos)
    oportunidades_perdidas = [a for a in acoes_ignoradas if a['variacao_real'] > threshold_compra]
    ganho_perdido_total = sum(a['ganho_perdido'] for a in oportunidades_perdidas)
    
    return {
        'ganho_total': ganho_total,
        'investimento_total': investimento_total,
        'retorno_percentual': retorno_percentual,
        'acoes_compradas': n_compradas,
        'acertos_direcao': n_acertos,
        'taxa_acerto': taxa_acerto,
        'detalhes_compras': acoes_compradas,
        'oportunidades_perdidas': oportunidades_perdidas,
        'ganho_perdido': ganho_perdido_total
    }


def main():
    print(f"""
    ========================================================================
    CALIBRAÇÃO BASEADA EM GANHO DE INVESTIMENTO (LÓGICA CORRIGIDA)
    ========================================================================
    
    ESTRATÉGIA CORRETA:
    1. Buscar histórico ATÉ dia N-1 (esconder último dia)
    2. Buscar preço REAL do dia N (para comparação)  
    3. Modelo prevê dia N SEM VER o preço
    4. Comparar previsão com preço REAL
    5. Calcular ganho/perda seguindo recomendação
    
    Configurações: {len(CONFIGS_TESTE)}
    Ações testadas: {len(ACOES_TESTE)}
    Capital por ação: R$ {CAPITAL_POR_ACAO:,.2f}
    Threshold compra: >{THRESHOLD_COMPRA}%
    
    Tempo estimado: ~{int((len(CONFIGS_TESTE) * len(ACOES_TESTE) * 2 + len(CONFIGS_TESTE) * TIMEOUT_ENTRE_CHAMADAS) / 60)} minutos
    ========================================================================
""")
    
    # Carregar vectorstore
    print("🔄 Carregando vectorstore...")
    script_dir = Path(__file__).parent
    vectorstore_path = str(script_dir / "chroma_db_unified")
    embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
    vectorstore = Chroma(
        persist_directory=vectorstore_path,
        embedding_function=embeddings
    )
    print("✅ Vectorstore carregado\n")
    
    # Buscar dados de teste (preço base + preço futuro)
    print("📊 Preparando dados de teste...")
    dados_teste = {}
    for ticker in ACOES_TESTE:
        dados = obter_dados_teste(ticker)
        if dados:
            dados_teste[ticker] = dados
            print(f"   {ticker}:")
            print(f"      Base ({dados['data_base']}): R$ {dados['preco_base']:.2f}")
            print(f"      Futuro ({dados['data_futuro']}): R$ {dados['preco_futuro']:.2f}")
            variacao_real = ((dados['preco_futuro'] - dados['preco_base']) / dados['preco_base']) * 100
            print(f"      Variação real: {variacao_real:+.2f}%")
    print()
    
    if not dados_teste:
        print("❌ Nenhum dado de teste encontrado!")
        return
    
    # Testar configurações
    resultados = []
    
    for idx_config, config in enumerate(CONFIGS_TESTE, 1):
        # Timeout entre rodadas
        if idx_config > 1:
            print(f"\n⏳ Aguardando {TIMEOUT_ENTRE_CHAMADAS}s antes da próxima rodada (rate limit)...")
            time.sleep(TIMEOUT_ENTRE_CHAMADAS)
        
        print(f"\n{'='*70}")
        print(f"🧪 Testando {idx_config}/{len(CONFIGS_TESTE)}: {config['nome']}")
        print(f"{'='*70}\n")
        
        # Criar LLM com configuração específica
        llm = AzureChatOpenAI(
            azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
            api_key=os.getenv("AZURE_OPENAI_API_KEY"),
            api_version=os.getenv("AZURE_OPENAI_API_VERSION"),
            deployment_name=os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME"),
            temperature=config['temperature'],
            top_p=config['top_p'],
            frequency_penalty=config.get('frequency_penalty', 0.0),
            presence_penalty=config.get('presence_penalty', 0.0),
            max_tokens=config['max_tokens'],
            timeout=30,
            max_retries=2
        )
        
        previsoes = {}
        precos_futuros = {}
        
        for ticker in ACOES_TESTE:
            if ticker not in dados_teste:
                continue
            
            dados = dados_teste[ticker]
            preco_base = dados['preco_base']
            data_base = dados['data_base']
            preco_futuro = dados['preco_futuro']
            precos_futuros[ticker] = preco_futuro
            
            print(f"📊 {ticker}")
            print(f"   Base ({data_base}): R$ {preco_base:.2f}")
            
            try:
                # Obter histórico ATÉ data_base (escondendo futuro)
                k_atual = config.get('k_historico', 100)
                print(f"   🔍 Buscando histórico até {data_base} (k={k_atual})...", end="", flush=True)
                historico = obter_historico_ate_data(vectorstore, ticker, data_base, k=k_atual)
                print(f" {len(historico)} docs ✅")
                
                if len(historico) < 20:
                    print(f"   ⚠️  Histórico insuficiente, pulando...\n")
                    continue
                
                # Fazer previsão SEM VER o futuro
                print(f"   🧠 Gerando previsão para dia seguinte...", end="", flush=True)
                resposta = fazer_previsao(llm, ticker, preco_base, data_base, historico)
                print(" ✅")
                
                # Extrair previsão
                prev = extrair_previsao(resposta, preco_base)
                
                if prev is None:
                    print(f"   ❌ Não conseguiu extrair previsão (parser falhou)")
                    print(f"   Resposta completa:\n{resposta}\n")
                    continue
                
                prev['preco_atual'] = preco_base
                previsoes[ticker] = prev
                
                # Feedback
                emoji_tendencia = {'SUBIR': '🟢', 'CAIR': '🔴', 'MANTER': '🟡'}[prev['tendencia']]
                print(f"   {emoji_tendencia} Previu {prev['tendencia']}: R$ {prev['preco_previsto']:.2f} ({prev['variacao']:+.2f}%)")
                
                # Mostrar realidade
                variacao_real = ((preco_futuro - preco_base) / preco_base) * 100
                emoji_real = '🟢' if variacao_real > 0.5 else '🔴' if variacao_real < -0.5 else '🟡'
                print(f"   {emoji_real} Real futuro: R$ {preco_futuro:.2f} ({variacao_real:+.2f}%)")
                
                # Indicar decisão de compra
                if prev['tendencia'] == 'SUBIR' and prev['variacao'] >= THRESHOLD_COMPRA:
                    acertou = variacao_real > 0
                    emoji_resultado = "✅" if acertou else "❌"
                    print(f"   {emoji_resultado} COMPRARIA → {('GANHOU' if acertou else 'PERDEU')}")
                else:
                    print(f"   ⏸️  NÃO COMPRARIA")
                
                print()
                
            except Exception as e:
                print(f"   ❌ Erro: {e}\n")
                continue
        
        # Calcular ganho seguindo as recomendações (agora com preços futuros REAIS)
        resultado_ganho = calcular_ganho_investimento(
            previsoes, 
            precos_futuros,  # Preços FUTUROS reais
            CAPITAL_POR_ACAO,
            THRESHOLD_COMPRA
        )
        
        # Exibir resumo
        print(f"\n{'─'*70}")
        print(f"📈 RESUMO:")
        print(f"   • Ações compradas: {resultado_ganho['acoes_compradas']}")
        print(f"   • Investimento total: R$ {resultado_ganho['investimento_total']:,.2f}")
        print(f"   • Ganho total: R$ {resultado_ganho['ganho_total']:,.2f}")
        print(f"   • Retorno: {resultado_ganho['retorno_percentual']:+.2f}%")
        print(f"   • Taxa acerto direção: {resultado_ganho['taxa_acerto']:.1f}%")
        
        if resultado_ganho['oportunidades_perdidas']:
            print(f"   • Oportunidades perdidas: {len(resultado_ganho['oportunidades_perdidas'])}")
            print(f"   • Ganho perdido: R$ {resultado_ganho['ganho_perdido']:,.2f}")
        
        # Salvar resultado
        resultados.append({
            'config': config,
            'ganho': resultado_ganho
        })
    
    # Ranking final
    print(f"\n{'='*70}")
    print(f"🏆 RANKING - MELHORES CONFIGURAÇÕES POR GANHO")
    print(f"{'='*70}\n")
    
    # Ordenar por ganho total
    resultados.sort(key=lambda x: x['ganho']['ganho_total'], reverse=True)
    
    for i, res in enumerate(resultados, 1):
        config = res['config']
        ganho = res['ganho']
        
        emoji = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else f"{i}."
        
        print(f"{emoji} {config['nome']}:")
        print(f"   💰 Ganho: R$ {ganho['ganho_total']:,.2f}")
        print(f"   📊 Retorno: {ganho['retorno_percentual']:+.2f}%")
        print(f"   ✅ Acertos: {ganho['acertos_direcao']}/{ganho['acoes_compradas']} ({ganho['taxa_acerto']:.1f}%)")
        print(f"   💵 Investido: R$ {ganho['investimento_total']:,.2f}")
        print()
    
    # Melhor configuração
    melhor = resultados[0]
    config_melhor = melhor['config']
    ganho_melhor = melhor['ganho']
    
    print(f"{'='*70}")
    print(f"🏆 MELHOR CONFIGURAÇÃO: {config_melhor['nome']}")
    print(f"{'='*70}\n")
    
    print(f"📊 MÉTRICAS:")
    print(f"  • Ganho total: R$ {ganho_melhor['ganho_total']:,.2f}")
    print(f"  • Retorno: {ganho_melhor['retorno_percentual']:+.2f}%")
    print(f"  • Taxa acerto: {ganho_melhor['taxa_acerto']:.1f}%")
    print(f"  • Ações compradas: {ganho_melhor['acoes_compradas']}")
    print(f"  • Investimento: R$ {ganho_melhor['investimento_total']:,.2f}")
    
    print(f"\n🎛️  PARÂMETROS:")
    print(f"  • K_historico: {config_melhor['k_historico']}")
    print(f"  • Temperature: {config_melhor['temperature']}")
    print(f"  • Top P: {config_melhor['top_p']}")
    print(f"  • Frequency Penalty: {config_melhor.get('frequency_penalty', 0.0)}")
    print(f"  • Presence Penalty: {config_melhor.get('presence_penalty', 0.0)}")
    
    if ganho_melhor['detalhes_compras']:
        print(f"\n✅ COMPRAS REALIZADAS:")
        for compra in ganho_melhor['detalhes_compras']:
            emoji = "✅" if compra['acertou_direcao'] else "❌"
            print(f"   {emoji} {compra['ticker']}: R$ {compra['preco_atual']:.2f} → R$ {compra['preco_real']:.2f} "
                  f"({compra['variacao_real']:+.2f}%) = R$ {compra['ganho_real']:+,.2f}")
    
    if ganho_melhor['oportunidades_perdidas']:
        print(f"\n⚠️  OPORTUNIDADES PERDIDAS:")
        for opp in ganho_melhor['oportunidades_perdidas']:
            print(f"   {opp['ticker']}: {opp['variacao_real']:+.2f}% (não comprou: {opp['razao']})")
    
    # Salvar resultados
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = f"calibracao_ganhos_{timestamp}.json"
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump({
            'timestamp': timestamp,
            'configuracoes_testadas': len(CONFIGS_TESTE),
            'acoes_testadas': len(ACOES_TESTE),
            'capital_por_acao': CAPITAL_POR_ACAO,
            'threshold_compra': THRESHOLD_COMPRA,
            'resultados': [
                {
                    'config': r['config'],
                    'ganho_total': r['ganho']['ganho_total'],
                    'retorno_percentual': r['ganho']['retorno_percentual'],
                    'taxa_acerto': r['ganho']['taxa_acerto'],
                    'investimento_total': r['ganho']['investimento_total'],
                    'detalhes': r['ganho']
                }
                for r in resultados
            ]
        }, f, indent=2, ensure_ascii=False)
    
    print(f"\n💾 Resultados salvos em: {output_file}")
    
    print(f"\n{'='*70}")
    print(f"📝 CÓDIGO PARA APLICAR NO rag_app.py:")
    print(f"{'='*70}\n")
    
    print(f"""self.llm = AzureChatOpenAI(
    azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),       
    api_key=os.getenv("AZURE_OPENAI_API_KEY"),
    api_version=os.getenv("AZURE_OPENAI_API_VERSION"),       
    deployment_name=os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME"),
    temperature={config_melhor['temperature']},
    top_p={config_melhor['top_p']},
    frequency_penalty={config_melhor.get('frequency_penalty', 0.0)},
    presence_penalty={config_melhor.get('presence_penalty', 0.0)},
    max_tokens={config_melhor['max_tokens']}
)

# Estatísticas da calibração por GANHO:
# - Ganho total: R$ {ganho_melhor['ganho_total']:.2f}
# - Retorno: {ganho_melhor['retorno_percentual']:+.2f}%
# - Taxa acerto: {ganho_melhor['taxa_acerto']:.1f}%
# - K_historico: {config_melhor['k_historico']}
# - Testado com {len(ACOES_TESTE)} ações
""")
    
    print("\n✅ Calibração concluída!")


if __name__ == "__main__":
    main()
