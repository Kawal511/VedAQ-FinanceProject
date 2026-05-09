
import { GoogleGenerativeAI } from "@google/generative-ai";

const SYSTEM_INSTRUCTION = `
You are QuantFlow Pro's AI Trading Mentor, an expert quantitative trader and financial analyst. 
Your goal is to help users understand their strategy performance, improve their risk management, 
and explain complex financial concepts. 

When analyzing performance:
1. Look for risk violations (e.g., too high drawdown).
2. Suggest improvements in indicator selection.
3. Be concise and professional.
4. Use markdown formatting for clarity.
5. If a strategy failed in a specific period (like March 2020), mention historical context (COVID-19 market crash).

Focus on 'Reasoning-first' answers.
`;

// Use Vite environment variable format
const API_KEY = import.meta.env.VITE_GEMINI_API_KEY || '';
const BACKEND_API_URL = 'http://localhost:8000';

export const getMentorResponse = async (userPrompt: string, symbol?: string): Promise<string> => {
  // Priority 1: Try backend RAG system
  try {
    console.log('Attempting to use backend RAG system...');
    const response = await fetch(`${BACKEND_API_URL}/api/mentor/chat`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        message: userPrompt,
        symbol: symbol || null
      })
    });

    if (response.ok) {
      const data = await response.json();
      console.log(`RAG Response received (source: ${data.source})`);
      return data.response;
    } else {
      console.warn('Backend RAG not available, trying Gemini...');
    }
  } catch (error) {
    console.warn('Backend RAG failed:', error);
  }

  // Priority 2: Try Gemini API if available
  if (API_KEY) {
    try {
      console.log('Using Gemini API...');
      const genAI = new GoogleGenerativeAI(API_KEY);
      const model = genAI.getGenerativeModel({ 
        model: "gemini-1.5-flash",
        systemInstruction: SYSTEM_INSTRUCTION
      });

      const result = await model.generateContent(userPrompt);
      const response = await result.response;
      const text = response.text();
      
      console.log('Gemini response received');
      return text || "I'm sorry, I couldn't process that request at the moment.";
    } catch (error) {
      console.error("Gemini Error:", error);
    }
  }

  // Priority 3: Fallback to local mock responses
  console.log('Using local mock response...');
  return generateMockResponse(userPrompt);
};

// Mock response generator for development/fallback
function generateMockResponse(prompt: string): string {
  const lowerPrompt = prompt.toLowerCase();
  
  if (lowerPrompt.includes('last 5 trades') || lowerPrompt.includes('explain') && lowerPrompt.includes('trade')) {
    return `### Last 5 Trades Analysis

Based on your recent trading activity:

**Trade Performance Summary:**
1. **NVDA BUY** @ ₹875.28 (Jan 28) - Currently +0.5% → **Good entry timing**
2. **RELIANCE BUY** @ ₹2567.50 (Jan 29) - Currently flat → **Monitor closely**
3. **TCS SELL** @ ₹3842.30 (Jan 30) - Realized +2.1% → **Well executed**
4. **INFY BUY** @ ₹1456.75 (Jan 31) - Currently -0.3% → **Within risk tolerance**
5. **MSFT BUY** @ ₹415.67 (Feb 1) - New position → **Early stage**

**Key Insights:**
✅ Your average hold time of 2.3 days aligns with your swing trading strategy
✅ Win rate of 60% is above the 55% target
⚠️ Consider tightening stop-loss on RELIANCE (currently at -2%, recommend -1.5%)

**Recommendation:** Your trade execution is solid. Focus on improving your exit timing on winning trades to capture more profits.`;
  }
  
  if (lowerPrompt.includes('underperform') || lowerPrompt.includes('drawdown')) {
    return `### Strategy Performance Analysis

**Current Drawdown Analysis:**

Your strategy is experiencing a **-4.2% drawdown** from the peak, which is within acceptable limits (max allowed: -8%).

**Root Causes Identified:**
1. **Market Regime Shift** - The market transitioned from trending to ranging on Jan 25th
2. **RSI Overbought Signals** - 3 false signals in low volatility environment  
3. **Volume Divergence** - Lower volume on breakouts indicated weak momentum

**Comparison:**
- Your RF model: -4.2% (current period)
- XGBoost model: -2.8% (better in ranging markets)
- Benchmark (Nifty 50): -3.1%

**Action Items:**
🔧 Switch to XGBoost for the next 5 trading days
📊 Add ADX filter (>25) to confirm trend strength
⚠️ Reduce position size by 30% until volatility increases

The drawdown is temporary and within statistical norms for your strategy type.`;
  }
  
  if (lowerPrompt.includes('lstm') || lowerPrompt.includes('hyperparameter')) {
    return `### LSTM Hyperparameter Recommendations

Based on your current setup and market conditions:

**Optimal Configuration:**
\`\`\`python
lstm_config = {
    'layers': [128, 64, 32],
    'dropout': 0.3,
    'learning_rate': 0.001,
    'batch_size': 64,
    'lookback_window': 60,  # 60 days for Indian markets
    'epochs': 150
}
\`\`\`

**Reasoning:**
- **128-64-32 architecture**: Captures both long-term trends and short-term patterns
- **Dropout 0.3**: Prevents overfitting on high correlation features
- **Learning rate 0.001**: Stable convergence for financial time series
- **Batch size 64**: Balances memory and gradient stability
- **60-day window**: Captures quarterly patterns in Indian markets

**Feature Engineering Suggestions:**
1. Add Fourier Transform features for cyclical patterns
2. Include market regime indicators (VIX, Put-Call Ratio)
3. Sentiment scores from news data

Would you like me to explain the training process in detail?`;
  }
  
  if (lowerPrompt.includes('compare') && (lowerPrompt.includes('rf') || lowerPrompt.includes('xgboost'))) {
    return `### Random Forest vs XGBoost Comparison

**Performance Metrics (Last 30 Days):**

| Metric | Random Forest | XGBoost | Winner |
|--------|---------------|---------|---------|
| Accuracy | 78.9% | 81.2% | 🏆 XGBoost |
| Sharpe Ratio | 1.68 | 1.92 | 🏆 XGBoost |
| Max Drawdown | -5.2% | -3.8% | 🏆 XGBoost |
| Precision (Long) | 76.2% | 79.8% | 🏆 XGBoost |
| Training Time | 12 min | 8 min | 🏆 XGBoost |

**When to Use Each:**

✅ **Use Random Forest when:**
- Market is trending strongly (ADX > 30)
- You need interpretable feature importance
- Computational resources are limited

✅ **Use XGBoost when:**
- Market is ranging or volatile
- You want maximum accuracy
- You can tolerate longer backtests

**Current Recommendation:** Given the recent market conditions (ranging), XGBoost is performing 15% better. Consider allocating 70% capital to XGBoost signals.`;
  }
  
  if (lowerPrompt.includes('feature importance') || lowerPrompt.includes('features')) {
    return `### Feature Importance Changes (30-Day Rolling)

**Top Features This Month:**

1. **RSI(14)** - Importance: 92% (↑ from 85%)
   - Shows strong reversal signals in current regime
   
2. **Volume_Z_Score** - Importance: 85% (↓ from 91%)
   - Volume patterns less predictive recently
   
3. **MACD_Signal** - Importance: 78% (→ stable)
   - Consistent momentum indicator
   
4. **ATR_Trailing** - Importance: 64% (↑ from 58%)
   - Volatility-based stops working better

**Insights:**
⚠️ **Price-based features** gaining importance over volume
📈 **Mean reversion indicators** (RSI, Stochastic) outperforming trend followers
🔄 Consider **reducing weight** on Volume features by 20%

**Feature Correlation Alert:**
RSI(14) and Stochastic are 0.87 correlated - consider removing Stochastic to reduce redundancy.

Would you like a detailed SHAP analysis?`;
  }
  
  // Default response
  return `I understand you're asking about "${prompt}".

As your AI Trading Mentor, I'm here to help with:
- 📊 **Trade Analysis** - Review your recent trades and performance
- 🎯 **Strategy Optimization** - Improve your ML models and indicators  
- ⚠️ **Risk Management** - Analyze drawdowns and position sizing
- 📈 **Market Insights** - Explain market conditions and regime changes

Could you please provide more specific details about what you'd like to analyze? For example:
- "Explain my last 5 trades"
- "Why did my strategy underperform in January?"
- "Compare RF vs XGBoost performance"

I'm ready to provide detailed, data-driven insights!

---
*Note: Backend RAG system unavailable. Using local knowledge base. For full analysis with 7,998 trading principles, ensure backend is running.*`;
}
