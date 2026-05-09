from sqlalchemy import create_engine

from sqlalchemy import text

engine = create_engine('postgresql://postgres:50023c88@localhost:5432/quant_db')
with engine.connect() as conn:
    result = conn.execute(text('SELECT * FROM public.market_data_equity_new LIMIT 1;'))
    print(result.fetchall())
