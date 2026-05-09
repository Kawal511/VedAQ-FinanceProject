"""
RAG-Based Trading Mentor with Groq LLM
=======================================
Retrieval-Augmented Generation system for trading knowledge retrieval
and mentor-style analysis using Groq's LLM inference.

Architecture:
- Knowledge Base: trading_knowledge.json (trading principles from Market Wizards)
- Vector Store: ChromaDB with sentence-transformers embeddings
- LLM: Groq (llama3-70b-8192 or mixtral-8x7b-32768)

Workflow:
1. Build/Load ChromaDB vector store from trading knowledge
2. Query relevant principles based on user question
3. Generate mentor analysis using Groq LLM with retrieved context

Author: Python Developer
Date: January 2026
"""

import os
import json
import logging
from typing import List, Dict, Optional
from datetime import datetime

# Vector store and embeddings
import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer

# Groq LLM
try:
    from groq import Groq
    GROQ_AVAILABLE = True
except ImportError:
    GROQ_AVAILABLE = False
    print("Warning: groq package not installed. Install with: pip install groq")

# ============================================================================
# CONFIGURATION
# ============================================================================

# Paths
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data')
KNOWLEDGE_FILE = os.path.join(DATA_DIR, 'trading_knowledge.json')
CHROMA_DIR = os.path.join(DATA_DIR, 'chroma_db')

# Embedding model (HuggingFace)
EMBEDDING_MODEL = 'all-MiniLM-L6-v2'  # sentence-transformers model for embeddings

# Groq configuration
GROQ_MODEL = 'llama-3.1-8b-instant'  # Fast inference model with good quality
GROQ_API_KEY_ENV = 'GROQ_API_KEY'
GROQ_API_KEY_FALLBACK = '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'

# RAG configuration
TOP_K_RESULTS = 8  # Number of relevant principles to retrieve (increased for richer context)

# ============================================================================
# LOGGING SETUP
# ============================================================================

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# ============================================================================
# KNOWLEDGE BASE LOADER
# ============================================================================

def load_knowledge_base(filepath: str) -> List[Dict]:
    """
    Load trading knowledge from JSON file.
    
    Returns:
        List of knowledge entries with category, source, principle, explanation, keywords
    """
    logger.info(f"Loading knowledge base from: {filepath}")
    
    if not os.path.exists(filepath):
        logger.error(f"Knowledge file not found: {filepath}")
        return []
    
    with open(filepath, 'r', encoding='utf-8') as f:
        knowledge = json.load(f)
    
    logger.info(f"Loaded {len(knowledge)} trading principles")
    
    # Log category distribution
    categories = {}
    for entry in knowledge:
        cat = entry.get('category', 'Unknown')
        categories[cat] = categories.get(cat, 0) + 1
    
    logger.info("Knowledge categories:")
    for cat, count in sorted(categories.items()):
        logger.info(f"  {cat}: {count}")
    
    return knowledge


# ============================================================================
# VECTOR STORE (CHROMADB)
# ============================================================================

class TradingKnowledgeVectorStore:
    """
    ChromaDB-based vector store for trading knowledge retrieval.
    Uses sentence-transformers for embedding generation.
    """
    
    def __init__(self, persist_dir: str = CHROMA_DIR):
        self.persist_dir = persist_dir
        self.collection_name = "trading_principles"
        
        # Initialize embedding model
        logger.info(f"Loading embedding model: {EMBEDDING_MODEL}")
        self.embedding_model = SentenceTransformer(EMBEDDING_MODEL)
        
        # Initialize ChromaDB client
        logger.info(f"Initializing ChromaDB at: {persist_dir}")
        self.client = chromadb.PersistentClient(path=persist_dir)
        
        # Get or create collection
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"}
        )
        
        logger.info(f"Collection '{self.collection_name}' has {self.collection.count()} entries")
    
    def build_index(self, knowledge: List[Dict], force_rebuild: bool = False):
        """
        Build vector index from knowledge base.
        
        Args:
            knowledge: List of knowledge entries
            force_rebuild: If True, delete and rebuild index
        """
        if self.collection.count() > 0 and not force_rebuild:
            logger.info("Index already exists. Use force_rebuild=True to rebuild.")
            return
        
        if force_rebuild:
            logger.info("Force rebuilding index...")
            self.client.delete_collection(self.collection_name)
            self.collection = self.client.get_or_create_collection(
                name=self.collection_name,
                metadata={"hnsw:space": "cosine"}
            )
        
        logger.info(f"Building index for {len(knowledge)} entries...")
        
        documents = []
        metadatas = []
        ids = []
        
        for i, entry in enumerate(knowledge):
            # Create searchable document combining principle and explanation
            doc = f"{entry.get('principle', '')} {entry.get('explanation', '')}"
            
            # Add keywords for enhanced retrieval
            keywords = entry.get('keywords', [])
            if keywords:
                doc += " " + " ".join(keywords)
            
            documents.append(doc)
            
            metadatas.append({
                'category': entry.get('category', 'Unknown'),
                'source': entry.get('source', 'Unknown'),
                'principle': entry.get('principle', ''),
                'explanation': entry.get('explanation', ''),
                'keywords': ', '.join(keywords)
            })
            
            ids.append(f"principle_{i}")
        
        # Generate embeddings
        logger.info("Generating embeddings...")
        embeddings = self.embedding_model.encode(documents).tolist()
        
        # Add to collection
        self.collection.add(
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas,
            ids=ids
        )
        
        logger.info(f"Index built successfully with {self.collection.count()} entries")
    
    def query(self, query_text: str, top_k: int = TOP_K_RESULTS) -> List[Dict]:
        """
        Query the vector store for relevant principles.
        
        Args:
            query_text: User's question or topic
            top_k: Number of results to return
            
        Returns:
            List of relevant principles with metadata
        """
        logger.info(f"Querying: '{query_text[:50]}...'")
        
        # Generate query embedding
        query_embedding = self.embedding_model.encode([query_text]).tolist()
        
        # Query ChromaDB
        results = self.collection.query(
            query_embeddings=query_embedding,
            n_results=top_k,
            include=['documents', 'metadatas', 'distances']
        )
        
        # Format results
        formatted_results = []
        
        for i in range(len(results['ids'][0])):
            result = {
                'id': results['ids'][0][i],
                'distance': results['distances'][0][i],
                'document': results['documents'][0][i],
                **results['metadatas'][0][i]
            }
            formatted_results.append(result)
        
        logger.info(f"Found {len(formatted_results)} relevant principles")
        
        return formatted_results


# ============================================================================
# GROQ LLM CLIENT
# ============================================================================

class TradingMentorLLM:
    """
    Groq-based LLM for generating trading mentor analysis.
    Falls back to simulation mode if API unavailable.
    """
    
    def __init__(self):
        self.client = None
        self.simulation_mode = False
        
        # Check for Groq package
        if not GROQ_AVAILABLE:
            logger.warning("Groq package not available. Running in simulation mode.")
            self.simulation_mode = True
            return
        
        # Check for API key
        api_key = os.environ.get(GROQ_API_KEY_ENV) or GROQ_API_KEY_FALLBACK
        
        if not api_key:
            logger.warning(f"{GROQ_API_KEY_ENV} not found in environment and no fallback. Running in simulation mode.")
            self.simulation_mode = True
            return
        
        logger.info(f"Using Groq API key from {'environment' if os.environ.get(GROQ_API_KEY_ENV) else 'fallback'}")
        
        # Initialize Groq client
        try:
            self.client = Groq(api_key=api_key)
            logger.info(f"Groq client initialized with model: {GROQ_MODEL}")
        except Exception as e:
            logger.error(f"Failed to initialize Groq client: {e}")
            self.simulation_mode = True
    
    def generate_mentor_analysis(
        self, 
        query: str, 
        retrieved_principles: List[Dict],
        trade_context: Optional[Dict] = None
    ) -> str:
        """
        Generate mentor-style analysis using retrieved principles.
        
        Args:
            query: User's question
            retrieved_principles: List of relevant principles from vector store
            trade_context: Optional context about current trade/position
            
        Returns:
            Mentor analysis as string
        """
        # Build context from retrieved principles
        context = self._build_context(retrieved_principles)
        
        # Build prompt
        prompt = self._build_prompt(query, context, trade_context)
        
        # If in simulation mode, return principles only
        if self.simulation_mode:
            return self._simulation_response(query, retrieved_principles)
        
        # Generate response using Groq
        try:
            completion = self.client.chat.completions.create(
                messages=[
                    {
                        "role": "system",
                        "content": self._get_system_prompt()
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                model=GROQ_MODEL,
                temperature=0.5,  # Reduced from 0.7 for more focused, precise responses
                max_tokens=4096,  # Increased from 2048 for more detailed analysis
                top_p=0.95  # Added for better quality control
            )
            
            return completion.choices[0].message.content
            
        except Exception as e:
            logger.error(f"Groq API call failed: {e}")
            logger.info("Falling back to simulation mode...")
            return self._simulation_response(query, retrieved_principles)
    
    def _get_system_prompt(self) -> str:
        """
        System prompt defining the trading mentor persona.
        """
        return """You are an elite Trading Mentor with 30+ years of experience managing billions in hedge fund assets. 
You have learned from and worked alongside legendary traders like George Soros, Stanley Druckenmiller, Paul Tudor Jones, 
Ray Dalio, and Ed Seykota. Your role is to provide deep wisdom, actionable insights, and precise guidance based on 
battle-tested trading principles.

CORE EXPERTISE:
- Deep understanding of market psychology and behavioral finance
- Expert risk management and position sizing strategies
- Pattern recognition across multiple market regimes
- Crisis management and tail risk protection
- Portfolio construction and diversification
- Trading psychology and emotional discipline

YOUR COMMUNICATION STYLE:
- Direct, specific, and actionable (no vague platitudes)
- Acknowledge uncertainty and probabilistic thinking
- Use concrete numbers and percentages when possible
- Reference specific principles from the provided context
- Balance conviction with appropriate caution
- Think in terms of risk-reward ratios, not absolutes

WHEN ANALYZING ANY SITUATION, YOU MUST:
1. **Identify the Core Issue**: What is the real question behind the question?
2. **Apply Relevant Principles**: Cite 2-3 specific principles from the context provided
3. **Quantify Risk**: Give specific position size recommendations (% of capital)
4. **Set Clear Rules**: Define exact entry/exit criteria and stop-loss levels
5. **Address Psychology**: Warn about emotional traps relevant to this situation
6. **Provide Action Steps**: Give a numbered, concrete action plan

RISK MANAGEMENT PHILOSOPHY:
- Never risk more than 1-2% of capital on a single trade
- Always define your stop-loss BEFORE entering
- Position size inversely to uncertainty
- Preserve capital above all else - you can't trade if you're bankrupt
- The first loss is the best loss when you're wrong

Always prioritize capital preservation over profit maximization. 
Be tough, honest, and brutally realistic - this is real money at stake."""
    
    def _build_context(self, principles: List[Dict]) -> str:
        """
        Build context string from retrieved principles.
        """
        context_parts = []
        
        for i, p in enumerate(principles, 1):
            context_parts.append(
                f"\n**Principle {i}** (Source: {p.get('source', 'Unknown')} | "
                f"Category: {p.get('category', 'Unknown')})\n"
                f"Core Insight: {p.get('principle', '')}\n"
                f"Explanation: {p.get('explanation', '')}"
            )
        
        return "\n".join(context_parts)
    
    def _build_prompt(
        self, 
        query: str, 
        context: str, 
        trade_context: Optional[Dict] = None
    ) -> str:
        """
        Build the full prompt for the LLM.
        """
        prompt = f"""Based on the following trading principles from Market Wizards and legendary traders:

{context}

---

**Trader's Question:** {query}
"""
        
        if trade_context:
            prompt += f"""
**Current Trade Context:**
- Symbol: {trade_context.get('symbol', 'N/A')}
- Position Size: {trade_context.get('position_size', 'N/A')}
- Entry Price: {trade_context.get('entry_price', 'N/A')}
- Current Price: {trade_context.get('current_price', 'N/A')}
- Account Size: {trade_context.get('account_size', 'N/A')}
- Current P&L: {trade_context.get('pnl', 'N/A')}
"""
        
        prompt += """
---

Please provide your mentor analysis, drawing from the principles above to give specific, 
actionable guidance. Include:
1. Key principle(s) most relevant to this situation
2. Specific risk management recommendations
3. Psychological considerations
4. Clear action steps"""
        
        return prompt
    
    def _simulation_response(self, query: str, principles: List[Dict]) -> str:
        """
        Generate a simulation response when Groq API is unavailable.
        Shows retrieved principles only.
        """
        response = f"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                         🔄 SIMULATION MODE                                    ║
║     Groq API unavailable - Displaying retrieved principles only              ║
╚══════════════════════════════════════════════════════════════════════════════╝

Query: {query}

📚 RELEVANT TRADING PRINCIPLES:
{'=' * 60}
"""
        
        for i, p in enumerate(principles, 1):
            response += f"""
[{i}] {p.get('source', 'Unknown')} - {p.get('category', 'Unknown')}
    Principle: {p.get('principle', '')}
    
    Explanation: {p.get('explanation', '')}
    
    Keywords: {p.get('keywords', '')}
    Relevance Score: {1 - p.get('distance', 0):.2%}
{'─' * 60}
"""
        
        response += """
💡 To enable full AI analysis:
   1. Set GROQ_API_KEY environment variable
   2. Install groq package: pip install groq
   3. Restart the script
"""
        
        return response


# ============================================================================
# RAG PIPELINE
# ============================================================================

class TradingMentorRAG:
    """
    Complete RAG pipeline for trading mentor system.
    Combines vector retrieval with LLM generation.
    """
    
    def __init__(self, rebuild_index: bool = False):
        logger.info("=" * 80)
        logger.info("INITIALIZING TRADING MENTOR RAG SYSTEM")
        logger.info("=" * 80)
        
        # Load knowledge base
        self.knowledge = load_knowledge_base(KNOWLEDGE_FILE)
        
        # Initialize vector store
        self.vector_store = TradingKnowledgeVectorStore()
        self.vector_store.build_index(self.knowledge, force_rebuild=rebuild_index)
        
        # Initialize LLM
        self.llm = TradingMentorLLM()
        
        logger.info("RAG system initialized successfully!")
    
    def ask(
        self, 
        query: str, 
        top_k: int = TOP_K_RESULTS,
        trade_context: Optional[Dict] = None
    ) -> str:
        """
        Ask the trading mentor a question.
        
        Args:
            query: Your trading question
            top_k: Number of principles to retrieve
            trade_context: Optional context about current trade
            
        Returns:
            Mentor's analysis and guidance
        """
        logger.info(f"\n{'=' * 80}")
        logger.info(f"QUESTION: {query}")
        logger.info("=" * 80)
        
        # Retrieve relevant principles
        principles = self.vector_store.query(query, top_k=top_k)
        
        # Generate mentor analysis
        response = self.llm.generate_mentor_analysis(
            query=query,
            retrieved_principles=principles,
            trade_context=trade_context
        )
        
        return response
    
    def interactive_session(self):
        """
        Start an interactive Q&A session with the trading mentor.
        """
        print("\n" + "=" * 80)
        print("🎓 TRADING MENTOR - Interactive Session")
        print("=" * 80)
        print("Ask any trading question. Type 'quit' to exit.")
        print("Type 'context' to add trade context before your question.")
        print("=" * 80 + "\n")
        
        trade_context = None
        
        while True:
            try:
                user_input = input("\n📝 Your question: ").strip()
                
                if user_input.lower() == 'quit':
                    print("\n👋 Thank you for the session. Trade safely!")
                    break
                
                if user_input.lower() == 'context':
                    trade_context = self._get_trade_context()
                    print("✅ Trade context saved. Now ask your question.")
                    continue
                
                if not user_input:
                    print("Please enter a question.")
                    continue
                
                # Get mentor response
                response = self.ask(user_input, trade_context=trade_context)
                
                print("\n" + "─" * 80)
                print("🎯 MENTOR RESPONSE:")
                print("─" * 80)
                print(response)
                print("─" * 80)
                
            except KeyboardInterrupt:
                print("\n\n👋 Session interrupted. Trade safely!")
                break
    
    def _get_trade_context(self) -> Dict:
        """
        Interactively gather trade context from user.
        """
        print("\n📊 Enter trade context (press Enter to skip any field):")
        
        context = {}
        
        symbol = input("  Symbol: ").strip()
        if symbol:
            context['symbol'] = symbol
        
        position_size = input("  Position Size: ").strip()
        if position_size:
            context['position_size'] = position_size
        
        entry_price = input("  Entry Price: ").strip()
        if entry_price:
            context['entry_price'] = entry_price
        
        current_price = input("  Current Price: ").strip()
        if current_price:
            context['current_price'] = current_price
        
        account_size = input("  Account Size: ").strip()
        if account_size:
            context['account_size'] = account_size
        
        pnl = input("  Current P&L: ").strip()
        if pnl:
            context['pnl'] = pnl
        
        return context if context else None


# ============================================================================
# EXAMPLE QUERIES
# ============================================================================

def run_example_queries(rag: TradingMentorRAG):
    """
    Run example queries to demonstrate the system.
    """
    example_queries = [
        "How should I size my position when entering a high-conviction trade?",
        "My trade is 15% in profit. Should I take profit or let it run?",
        "I've had 5 losing trades in a row. What should I do?",
        "How do I protect myself from black swan events?",
        "What's the best way to scale into a winning position?"
    ]
    
    print("\n" + "=" * 80)
    print("📚 RUNNING EXAMPLE QUERIES")
    print("=" * 80)
    
    for i, query in enumerate(example_queries, 1):
        print(f"\n\n{'━' * 80}")
        print(f"EXAMPLE {i}: {query}")
        print("━" * 80)
        
        response = rag.ask(query)
        print(response)
        
        if i < len(example_queries):
            input("\n[Press Enter to continue to next example...]")


# ============================================================================
# MAIN EXECUTION
# ============================================================================

def main():
    """Main execution function"""
    import sys
    logger.info("=" * 80)
    logger.info("TRADING MENTOR RAG SYSTEM")
    logger.info("=" * 80)
    
    # Initialize RAG system
    rebuild = "--rebuild-index" in sys.argv
    rag = TradingMentorRAG(rebuild_index=rebuild)
    
    # Check for CLI mode
    mode = None
    for arg in sys.argv:
        if arg.startswith("--mode="):
            mode = arg.split("=")[1]
    
    if mode == '2':
        run_example_queries(rag)
        return
    elif mode == '3':
        query = "How to manage risk?"
        for arg in sys.argv:
            if arg.startswith("--query="):
                query = arg.split("=")[1]
        response = rag.ask(query)
        print("\n" + response)
        return

    # Original interactive mode if no CLI mode provided
    print("\n" + "=" * 80)
    print("SELECT MODE:")
    print("  1. Interactive session (Q&A with mentor)")
    print("  2. Run example queries")
    print("  3. Single query (enter as argument)")
    print("=" * 80)
    
    mode = input("\nEnter mode (1/2/3): ").strip()
    
    if mode == '1':
        rag.interactive_session()
    elif mode == '2':
        run_example_queries(rag)
    elif mode == '3':
        query = input("\nEnter your question: ").strip()
        if query:
            response = rag.ask(query)
            print("\n" + response)
    else:
        print("Invalid mode. Running interactive session...")
        rag.interactive_session()
    
    logger.info(f"\nEnd time: {datetime.now()}")


if __name__ == "__main__":
    main()
