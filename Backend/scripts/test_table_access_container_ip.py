from sqlalchemy import create_engine, text

# Try connecting to the container's internal IP
engine = create_engine('postgresql://postgres:50023c88@172.18.0.2:5432/quant_db')
with engine.connect() as conn:
    result = conn.execute(text('SELECT * FROM public.market_data_equity_new LIMIT 1;'))
    print(result.fetchall())
