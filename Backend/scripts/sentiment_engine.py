"""
NEWS & SENTIMENT PIPELINE
========================
Comprehensive sentiment analysis system using NewsAPI + FinBERT.

Features:
- Real-time news fetching from NewsAPI
- FinBERT sentiment analysis (ProsusAI/finbert)
- PostgreSQL storage with deduplication
- Integration with The Council multi-agent system

Architecture:
1. Data Ingestion: NewsAPI -> Article metadata
2. Sentiment Analysis: FinBERT -> Compound score [-1.0, +1.0]
3. Database Storage: PostgreSQL with upsert logic
4. Query Interface: get_latest_sentiment() for The Council

Author: Senior Data Engineer
Date: January 2026
"""

import os
import sys
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import logging
from dotenv import load_dotenv

# Third-party imports
try:
    from newsapi import NewsApiClient
    from transformers import pipeline
    import torch
    import sqlalchemy as sa
    from sqlalchemy import create_engine, Table, Column, MetaData
    from sqlalchemy.dialects.postgresql import insert
except ImportError as e:
    print(f"❌ Missing required package: {e}")
    print("Install with: pip install newsapi-python transformers torch python-dotenv sqlalchemy psycopg2-binary")
    sys.exit(1)

# Load environment variables from .env file
load_dotenv()

# Configuration
DATABASE_URL = "postgresql://postgres:50023c88@localhost:5432/quant_db"
NEWS_API_KEY = os.getenv("NEWS_API_KEY")
CACHE_HOURS = 24  # How long to consider news "fresh"

# Logging setup
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Validate API key
if not NEWS_API_KEY:
    logger.error("❌ NEWS_API_KEY not found in environment variables!")
    logger.error("   Please set it in the .env file or environment.")
    sys.exit(1)


class SentimentEngine:
    """
    Main sentiment analysis engine.
    
    Workflow:
    1. Fetch news from NewsAPI
    2. Analyze sentiment with FinBERT
    3. Store in PostgreSQL
    4. Query for latest sentiment
    """
    
    def __init__(self, db_url: str = DATABASE_URL):
        """Initialize the sentiment engine."""
        self.db_url = db_url
        self.engine = None
        self.metadata = MetaData()
        self.news_table = None
        self.newsapi = None
        self.sentiment_analyzer = None
        
        # Initialize components
        self._init_database()
        self._init_newsapi()
        self._init_sentiment_model()
        
    def _init_database(self):
        """Initialize database connection and create table if needed."""
        try:
            self.engine = create_engine(self.db_url)
            
            # Define news_sentiment table schema
            self.news_table = Table(
                'news_sentiment',
                self.metadata,
                Column('article_id', sa.Integer, primary_key=True, autoincrement=True),
                Column('time', sa.TIMESTAMP(timezone=True), nullable=False),
                Column('symbol', sa.Text, nullable=False),
                Column('headline', sa.Text, nullable=False),
                Column('source', sa.Text),
                Column('url', sa.Text, unique=True),
                Column('sentiment_score', sa.Float),
                Column('sentiment_label', sa.Text),
                Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.func.now())
            )
            
            # Create table if it doesn't exist
            self.metadata.create_all(self.engine)
            logger.info("✅ Database connection established")
            logger.info("✅ news_sentiment table ready")
            
        except Exception as e:
            logger.error(f"❌ Database initialization failed: {e}")
            raise
    
    def _init_newsapi(self):
        """Initialize NewsAPI client."""
        try:
            self.newsapi = NewsApiClient(api_key=NEWS_API_KEY)
            logger.info("✅ NewsAPI client initialized")
        except Exception as e:
            logger.error(f"❌ NewsAPI initialization failed: {e}")
            logger.warning("   System will continue but news fetching will fail")
    
    def _init_sentiment_model(self):
        """Initialize FinBERT sentiment analysis model."""
        try:
            logger.info("🔄 Loading FinBERT model (this may take a moment)...")
            
            # Use GPU if available
            device = 0 if torch.cuda.is_available() else -1
            device_name = "GPU" if device == 0 else "CPU"
            
            self.sentiment_analyzer = pipeline(
                "sentiment-analysis",
                model="ProsusAI/finbert",
                device=device
            )
            
            logger.info(f"✅ FinBERT model loaded successfully ({device_name})")
            
        except Exception as e:
            logger.error(f"❌ FinBERT initialization failed: {e}")
            logger.warning("   System will continue but sentiment analysis will fail")
    
    def fetch_news(
        self, 
        query: str, 
        from_date: Optional[datetime] = None,
        language: str = 'en',
        sort_by: str = 'publishedAt'
    ) -> List[Dict]:
        """
        Fetch news articles from NewsAPI.
        
        Args:
            query: Search query (e.g., 'NVDA', 'Reliance Industries')
            from_date: Start date for news (default: 7 days ago)
            language: Language code (default: 'en')
            sort_by: Sorting method (default: 'publishedAt')
            
        Returns:
            List of article dictionaries
        """
        if not self.newsapi:
            logger.warning("⚠️ NewsAPI not initialized")
            return []
        
        # Default to last 7 days
        if from_date is None:
            from_date = datetime.now() - timedelta(days=7)
        
        try:
            logger.info(f"📰 Fetching news for '{query}'...")
            
            response = self.newsapi.get_everything(
                q=query,
                from_param=from_date.strftime('%Y-%m-%d'),
                language=language,
                sort_by=sort_by,
                page_size=100  # Max articles
            )
            
            articles = response.get('articles', [])
            logger.info(f"✅ Fetched {len(articles)} articles for '{query}'")
            
            return articles
            
        except Exception as e:
            logger.error(f"❌ NewsAPI fetch failed for '{query}': {e}")
            return []
    
    def analyze_sentiment(self, text: str) -> Tuple[float, str]:
        """
        Analyze sentiment of text using FinBERT.
        
        Args:
            text: Text to analyze (headline or article content)
            
        Returns:
            Tuple of (compound_score, label)
            - compound_score: Float between -1.0 (negative) and +1.0 (positive)
            - label: 'positive', 'negative', or 'neutral'
        """
        if not self.sentiment_analyzer:
            logger.warning("⚠️ Sentiment analyzer not initialized")
            return 0.0, 'neutral'
        
        try:
            # FinBERT returns: [{'label': 'positive', 'score': 0.95}]
            result = self.sentiment_analyzer(text[:512])[0]  # Limit to 512 chars
            
            label = result['label'].lower()
            score = result['score']
            
            # Calculate compound score: Positive - Negative
            if label == 'positive':
                compound_score = score
            elif label == 'negative':
                compound_score = -score
            else:  # neutral
                compound_score = 0.0
            
            return compound_score, label
            
        except Exception as e:
            logger.error(f"❌ Sentiment analysis failed: {e}")
            return 0.0, 'neutral'
    
    def store_news(self, symbol: str, articles: List[Dict]):
        """
        Store news articles with sentiment in database.
        
        Args:
            symbol: Stock symbol (e.g., 'NVDA')
            articles: List of article dictionaries from NewsAPI
        """
        if not articles:
            logger.info("ℹ️ No articles to store")
            return
        
        stored_count = 0
        skipped_count = 0
        
        with self.engine.connect() as conn:
            for article in articles:
                try:
                    # Extract article data
                    headline = article.get('title', '')
                    if not headline:
                        continue
                    
                    url = article.get('url', '')
                    source = article.get('source', {}).get('name', 'Unknown')
                    published_at = article.get('publishedAt', '')
                    
                    # Parse timestamp
                    try:
                        time = datetime.fromisoformat(published_at.replace('Z', '+00:00'))
                    except:
                        time = datetime.now()
                    
                    # Analyze sentiment
                    sentiment_score, sentiment_label = self.analyze_sentiment(headline)
                    
                    # Upsert to database (prevent duplicates by URL)
                    stmt = insert(self.news_table).values(
                        time=time,
                        symbol=symbol,
                        headline=headline,
                        source=source,
                        url=url,
                        sentiment_score=sentiment_score,
                        sentiment_label=sentiment_label
                    ).on_conflict_do_nothing(index_elements=['url'])
                    
                    result = conn.execute(stmt)
                    conn.commit()
                    
                    if result.rowcount > 0:
                        stored_count += 1
                        logger.debug(f"✅ Stored: {headline[:50]}... | Sentiment: {sentiment_score:.3f}")
                    else:
                        skipped_count += 1
                        
                except Exception as e:
                    logger.error(f"❌ Failed to store article: {e}")
                    continue
        
        logger.info(f"✅ Stored {stored_count} new articles, skipped {skipped_count} duplicates")
    
    def get_latest_sentiment(self, symbol: str) -> Dict:
        """
        Get latest sentiment for a symbol (for The Council).
        
        Args:
            symbol: Stock symbol (e.g., 'NVDA')
            
        Returns:
            Dictionary with:
            - average_sentiment: Mean sentiment score
            - top_headlines: List of top 3 recent headlines with scores
            - article_count: Number of articles in last 24 hours
            - needs_refresh: True if data is stale
        """
        cutoff_time = datetime.now() - timedelta(hours=CACHE_HOURS)
        
        try:
            with self.engine.connect() as conn:
                # Query recent articles (24-hour rolling window)
                query = sa.text("""
                    SELECT headline, sentiment_score, sentiment_label, time, source
                    FROM news_sentiment
                    WHERE symbol = :symbol
                      AND time >= NOW() - INTERVAL '24 HOURS'
                    ORDER BY time DESC
                    LIMIT 10
                """)
                
                result = conn.execute(query, {
                    'symbol': symbol
                })
                
                articles = result.fetchall()
                
                if not articles:
                    logger.warning(f"⚠️ No recent news for {symbol}, triggering fetch...")
                    self.fetch_and_store(symbol)
                    # Re-query after fetch
                    result = conn.execute(query, {
                        'symbol': symbol
                    })
                    articles = result.fetchall()
                
                if not articles:
                    return {
                        'average_sentiment': 0.0,
                        'top_headlines': [],
                        'article_count': 0,
                        'needs_refresh': True
                    }
                
                # Calculate average sentiment
                sentiments = [row[1] for row in articles if row[1] is not None]
                avg_sentiment = sum(sentiments) / len(sentiments) if sentiments else 0.0
                
                # Get top 3 headlines
                top_headlines = [
                    {
                        'headline': row[0],
                        'sentiment_score': row[1],
                        'sentiment_label': row[2],
                        'time': row[3].strftime('%Y-%m-%d %H:%M'),
                        'source': row[4]
                    }
                    for row in articles[:3]
                ]
                
                return {
                    'average_sentiment': round(avg_sentiment, 4),
                    'top_headlines': top_headlines,
                    'article_count': len(articles),
                    'needs_refresh': False
                }
                
        except Exception as e:
            logger.error(f"❌ Failed to get sentiment for {symbol}: {e}")
            return {
                'average_sentiment': 0.0,
                'top_headlines': [],
                'article_count': 0,
                'needs_refresh': True
            }
    
    def fetch_and_store(self, symbol: str):
        """
        Fetch news and store with sentiment (all-in-one).
        
        Args:
            symbol: Stock symbol (e.g., 'NVDA')
        """
        logger.info(f"🔄 Fetching and analyzing news for {symbol}...")
        
        # Fetch news
        articles = self.fetch_news(query=symbol, from_date=datetime.now() - timedelta(days=7))
        
        # Store with sentiment
        self.store_news(symbol=symbol, articles=articles)
        
        logger.info(f"✅ News pipeline complete for {symbol}")


# --- COMMAND LINE INTERFACE ---

def main():
    """CLI for sentiment engine."""
    print("\n" + "="*60)
    print("  📰 NEWS & SENTIMENT PIPELINE")
    print("="*60 + "\n")
    
    # Initialize engine
    engine = SentimentEngine()
    
    # Test symbols
    test_symbols = ['NVDA', 'GOOGL', 'META', 'AAPL', 'MSFT']
    
    print(f"🎯 Fetching news for {len(test_symbols)} symbols...\n")
    
    for symbol in test_symbols:
        print(f"\n--- Processing {symbol} ---")
        engine.fetch_and_store(symbol)
        
        # Get latest sentiment
        sentiment_data = engine.get_latest_sentiment(symbol)
        
        print(f"\n📊 {symbol} Sentiment Summary:")
        print(f"   Average Sentiment: {sentiment_data['average_sentiment']:.4f}")
        print(f"   Article Count: {sentiment_data['article_count']}")
        print(f"\n   📰 Top Headlines:")
        for i, article in enumerate(sentiment_data['top_headlines'], 1):
            print(f"   {i}. [{article['sentiment_label'].upper()}] {article['headline'][:60]}...")
            print(f"      Score: {article['sentiment_score']:.3f} | {article['source']} | {article['time']}")
        
        print("\n" + "-"*60)
    
    print("\n✅ Sentiment pipeline complete!")
    print("   Data stored in: news_sentiment table")
    print("   The Council can now access real-time sentiment!\n")


if __name__ == "__main__":
    main()
