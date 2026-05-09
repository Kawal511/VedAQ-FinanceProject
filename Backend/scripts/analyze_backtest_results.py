"""
Generate RAG-powered analysis of backtest results
"""
import os
os.environ['GROQ_API_KEY'] = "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"

from build_and_run_rag import TradingMentorRAG

# Initialize RAG system
print("=" * 80)
print("INITIALIZING TRADING MENTOR FOR BACKTEST ANALYSIS")
print("=" * 80)
rag = TradingMentorRAG(rebuild_index=False)

# Backtest results context
backtest_context = {
    'strategy': 'Meta-Learner Ensemble with Asymmetric 2:1 Risk/Reward',
    'total_return': '-65.52%',
    'win_rate': '33.82%',
    'total_trades': '4,205',
    'win_loss_ratio': '1.44x',
    'avg_win': '$128.76',
    'avg_loss': '$89.33',
    'max_drawdown': '-66.64%',
    'sharpe_ratio': '-2.23',
    'exit_breakdown': 'SL: 65.40%, TP: 31.49%, TIME: 3.12%',
    'best_symbols': 'KOTAKBANK.NS (+$15,169), MARUTI.NS (+$14,791), RELIANCE.NS (+$13,650)',
    'worst_symbols': '^IXIC (-$17,568), ^GSPC (-$16,310), TCS.NS (-$12,420)'
}

print("\n" + "=" * 80)
print("BACKTEST RESULTS SUMMARY")
print("=" * 80)
for key, value in backtest_context.items():
    print(f"{key:20s}: {value}")

# Analysis questions
questions = [
    """I ran a backtest with these results: 
    - Total Return: -65.52%
    - Win Rate: 33.82% (1,422 wins / 2,783 losses)
    - Win/Loss Ratio: 1.44x (avg win $128.76 vs avg loss $89.33)
    - 4,205 trades executed
    - Max Drawdown: -66.64%
    - Exit Analysis: 65.40% hit stop-loss, 31.49% hit take-profit
    
    The strategy uses 2:1 asymmetric risk/reward (2% TP / 1% SL) with a Meta-Learner ensemble model.
    What are the key problems with this strategy and what should I fix?""",
    
    """Given that 65.40% of trades hit stop-loss while only 31.49% hit take-profit, but I'm still getting 
    a 1.44x win/loss ratio, what does this tell me about my strategy? Is the asymmetric 2:1 exit working 
    as intended or do I need to adjust my exit rules?""",
    
    """My best performing symbols were KOTAKBANK.NS (+$15,169), MARUTI.NS (+$14,791), and RELIANCE.NS (+$13,650),
    while worst were ^IXIC (-$17,568), ^GSPC (-$16,310), and TCS.NS (-$12,420). The indices (^IXIC, ^GSPC) 
    caused major losses. Should I focus only on individual stocks and avoid indices entirely?"""
]

for i, question in enumerate(questions, 1):
    print("\n\n" + "=" * 80)
    print(f"ANALYSIS QUESTION {i}/{len(questions)}")
    print("=" * 80)
    print(f"\nQ: {question[:200]}...")
    print("\n" + "-" * 80)
    
    response = rag.ask(question)
    print(response)
    print("-" * 80)

print("\n\n" + "=" * 80)
print("BACKTEST ANALYSIS COMPLETE")
print("=" * 80)
