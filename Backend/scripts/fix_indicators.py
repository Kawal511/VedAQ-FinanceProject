import pandas as pd
import numpy as np
from sqlalchemy import create_engine, text
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

DATABASE_URL = "postgresql://postgres:50023c88@localhost:5432/quant_db"
engine = create_engine(DATABASE_URL)

def calculate_rsi(series, period=14):
    delta = series.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    rs = gain / loss
    return 100 - (100 / (1 + rs))

def main():
    logger.info("Fetching data from market_data_equity...")
    df = pd.read_sql("SELECT time, symbol, close FROM market_data_equity ORDER BY symbol, time", engine)
    
    if df.empty:
        logger.error("No data found in market_data_equity")
        return

    logger.info(f"Processing {len(df)} rows...")
    
    results = []
    for symbol in df['symbol'].unique():
        symbol_df = df[df['symbol'] == symbol].copy()
        symbol_df['sma_200'] = symbol_df['close'].rolling(200).mean()
        symbol_df['rsi_14'] = calculate_rsi(symbol_df['close'], 14)
        symbol_df['return_1d'] = symbol_df['close'].pct_change()
        # Add basic SMA 50 for good measure
        symbol_df['sma_50'] = symbol_df['close'].rolling(50).mean()
        results.append(symbol_df)
    
    final_df = pd.concat(results)
    
    logger.info("Updating database...")
    with engine.begin() as conn:
        for idx, row in final_df.dropna().iterrows():
            conn.execute(text("""
                UPDATE market_data_equity 
                SET sma_200 = :sma, rsi_14 = :rsi, return_1d = :ret, sma_50 = :s50
                WHERE symbol = :sym AND time = :t
            """), {
                "sma": row['sma_200'],
                "rsi": row['rsi_14'],
                "ret": row['return_1d'],
                "s50": row['sma_50'],
                "sym": row['symbol'],
                "t": row['time']
            })
            
    logger.info("Technical indicators updated successfully!")

if __name__ == "__main__":
    main()
