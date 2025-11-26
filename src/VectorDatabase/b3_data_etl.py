"""ETL para dados históricos da B3 usando yahooquery -> SQLite"""

import sqlite3
import logging
import sys
import time
from datetime import datetime, timedelta

import pandas as pd
from yahooquery import Ticker

# Configuração
DB_PATH = "data/stock_prices.db"
LOG_PATH = f"data/b3_etl_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
    handlers=[
        logging.FileHandler(LOG_PATH, encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger()

# Top 100 ações mais líquidas da B3
ACOES_B3 = [
    "PETR3.SA", "PETR4.SA", "PRIO3.SA", "RRRP3.SA", "RECV3.SA",
    "VALE3.SA", "CSNA3.SA", "GGBR4.SA", "USIM5.SA", "GOAU4.SA",
    "BBAS3.SA", "ITUB4.SA", "BBDC4.SA", "SANB11.SA", "BPAC11.SA",
    "MGLU3.SA", "LREN3.SA", "ARZZ3.SA", "PETZ3.SA", "VIIA3.SA",
    "LWSA3.SA", "SOMA3.SA", "ALPA4.SA", "AMER3.SA", "GUAR3.SA",
    "ABEV3.SA", "JBSS3.SA", "BRFS3.SA", "MRFG3.SA", "BEEF3.SA",
    "SMTO3.SA", "NTCO3.SA", "MRVE3.SA", "CYRE3.SA", "EVEN3.SA",
    "EZTC3.SA", "TEND3.SA", "LAVV3.SA", "CVCB3.SA", "ELET3.SA",
    "ELET6.SA", "CPFE3.SA", "CMIG4.SA", "EGIE3.SA", "TAEE11.SA",
    "CPLE6.SA", "NEOE3.SA", "ENGI11.SA", "ENEV3.SA", "VIVT3.SA",
    "TIMS3.SA", "SUZB3.SA", "KLBN11.SA", "RAIL3.SA", "RADL3.SA",
    "EMBR3.SA", "AZUL4.SA", "GOLL4.SA", "B3SA3.SA", "CIEL3.SA",
    "BBSE3.SA", "PSSA3.SA", "RDOR3.SA", "HAPV3.SA", "GNDI3.SA",
    "FLRY3.SA", "ODPV3.SA", "TOTS3.SA", "POSI3.SA", "COGN3.SA",
    "YDUQ3.SA", "UGPA3.SA", "UNIP6.SA", "MULT3.SA", "WEGE3.SA",
    "RAIZ4.SA", "LEVE3.SA", "POMO4.SA", "AZEV4.SA", "TUPY3.SA",
    "FHER3.SA", "SLCE3.SA", "CAML3.SA", "BRML3.SA", "IGTI11.SA",
    "RENT3.SA", "VBBR3.SA", "IRBR3.SA", "SBSP3.SA", "SAPR11.SA"
]


def criar_tabela_stock_prices():
    """Cria tabela e índices no SQLite"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS stock_prices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker TEXT NOT NULL,
            date DATE NOT NULL,
            open REAL,
            high REAL,
            low REAL,
            close REAL,
            volume INTEGER,
            adjclose REAL,
            data_coleta TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(ticker, date)
        )
    """)
    
    for idx_name, idx_cols in [
        ("idx_ticker", "ticker"),
        ("idx_date", "date"),
        ("idx_ticker_date", "ticker, date")
    ]:
        cursor.execute(f"CREATE INDEX IF NOT EXISTS {idx_name} ON stock_prices({idx_cols})")
    
    conn.commit()
    conn.close()
    logger.info("✅ Tabela stock_prices criada/verificada")


def coletar_dados_acao(ticker_name, periodo_meses=4):
    """Coleta dados históricos via yahooquery"""
    try:
        end_date = datetime.now()
        start_date = end_date - timedelta(days=periodo_meses * 30)
        
        df = Ticker(ticker_name).history(
            start=start_date.strftime('%Y-%m-%d'),
            end=end_date.strftime('%Y-%m-%d')
        )
        
        if df.empty or isinstance(df, dict):
            logger.warning(f"⚠️ {ticker_name}: Sem dados")
            return None
        
        df = df.reset_index()
        df['ticker'] = ticker_name
        df.columns = df.columns.str.lower()
        
        return df[['ticker', 'date', 'open', 'high', 'low', 'close', 'volume', 'adjclose']]
        
    except Exception as e:
        logger.error(f"❌ {ticker_name}: {type(e).__name__}")
        return None


def salvar_em_sqlite(df, ticker_name):
    """Salva DataFrame no SQLite com tratamento de duplicatas"""
    if df is None or df.empty:
        return
    
    conn = sqlite3.connect(DB_PATH)
    
    try:
        df.to_sql('stock_prices', conn, if_exists='append', index=False)
        logger.info(f"✅ {ticker_name}: {len(df)} registros")
        
    except sqlite3.IntegrityError:
        cursor = conn.cursor()
        for _, row in df.iterrows():
            cursor.execute("""
                INSERT OR REPLACE INTO stock_prices 
                (ticker, date, open, high, low, close, volume, adjclose)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, tuple(row))
        conn.commit()
        logger.info(f"✅ {ticker_name}: {len(df)} registros (atualizados)")
    
    finally:
        conn.close()


def executar_etl(periodo_meses=4, delay_entre_acoes=1):
    """Executa ETL completo para todas as ações da B3"""
    logger.info("="*70)
    logger.info("🚀 INICIANDO ETL DE DADOS DA B3")
    logger.info("="*70)
    logger.info(f"📊 Ações: {len(ACOES_B3)}")
    logger.info(f"📅 Período: {periodo_meses} meses")
    logger.info(f"⏱️ Tempo estimado: ~{len(ACOES_B3) * delay_entre_acoes / 60:.1f} min")
    logger.info(f"💾 Log: {LOG_PATH}\n")
    
    criar_tabela_stock_prices()
    
    sucesso = falhas = total_registros = 0
    
    for idx, ticker_name in enumerate(ACOES_B3, 1):
        logger.info(f"[{idx}/{len(ACOES_B3)}] {ticker_name}...")
        
        df = coletar_dados_acao(ticker_name, periodo_meses)
        
        if df is not None:
            salvar_em_sqlite(df, ticker_name)
            sucesso += 1
            total_registros += len(df)
        else:
            falhas += 1
        
        if idx < len(ACOES_B3):
            time.sleep(delay_entre_acoes)
    
    logger.info("\n" + "="*70)
    logger.info("🎉 ETL CONCLUÍDO!")
    logger.info("="*70)
    logger.info(f"✅ Sucessos: {sucesso}/{len(ACOES_B3)} ({sucesso/len(ACOES_B3)*100:.1f}%)")
    logger.info(f"❌ Falhas: {falhas}")
    logger.info(f"📊 Total de registros: {total_registros:,}")
    if sucesso > 0:
        logger.info(f"📈 Média por ação: {total_registros/sucesso:.0f} dias")
    logger.info(f"💾 Database: {DB_PATH}")
    logger.info(f"📝 Log: {LOG_PATH}")
    logger.info("="*70)


def verificar_dados():
    """Exibe estatísticas dos dados coletados"""
    conn = sqlite3.connect(DB_PATH)
    
    queries = {
        "Total de registros": "SELECT COUNT(*) as total FROM stock_prices",
        "Total de ações": "SELECT COUNT(DISTINCT ticker) as total FROM stock_prices",
        "Período": "SELECT MIN(date) as inicio, MAX(date) as fim FROM stock_prices"
    }
    
    for label, query in queries.items():
        df = pd.read_sql(query, conn)
        if 'total' in df.columns:
            print(f"� {label}: {df['total'].iloc[0]:,}")
        else:
            print(f"📅 {label}: {df['inicio'].iloc[0]} a {df['fim'].iloc[0]}")
    
    df_top = pd.read_sql("""
        SELECT ticker, COUNT(*) as registros 
        FROM stock_prices 
        GROUP BY ticker 
        ORDER BY registros DESC 
        LIMIT 5
    """, conn)
    print(f"\n🏆 Top 5 ações:")
    print(df_top.to_string(index=False))
    
    conn.close()


if __name__ == "__main__":
    executar_etl(periodo_meses=4, delay_entre_acoes=1)
    verificar_dados()
