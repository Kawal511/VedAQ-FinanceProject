
import React, { useState, useRef, useEffect } from 'react';
import { Send, User, Bot, Sparkles, AlertCircle, TrendingUp, History, BarChart4 } from 'lucide-react';
import { getMentorResponse } from '../services/gemini';

interface Message {
  role: 'user' | 'ai';
  content: string;
  timestamp: string;
}

const TradingMentor: React.FC = () => {
  const [input, setInput] = useState('');
  const [messages, setMessages] = useState<Message[]>([
    {
      role: 'ai',
      content: "Hello! I'm VEDA. Your AI Mentor. I can help you analyze your trading performance, explain market dynamics, or suggest improvements to your ML models. How can I assist you today?",
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    }
  ]);
  const [isLoading, setIsLoading] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages]);

  const handleSend = async () => {
    if (!input.trim() || isLoading) return;

    const userMessage: Message = {
      role: 'user',
      content: input,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    };

    setMessages(prev => [...prev, userMessage]);
    setInput('');
    setIsLoading(true);

    const aiResponseText = await getMentorResponse(input);
    
    const aiMessage: Message = {
      role: 'ai',
      content: aiResponseText,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    };

    setMessages(prev => [...prev, aiMessage]);
    setIsLoading(false);
  };

  const handleQuickAction = (query: string) => {
    if (isLoading) return;
    
    setInput(query);
    // Auto-send after a short delay to show the input
    setTimeout(() => {
      if (query.trim()) {
        const userMessage: Message = {
          role: 'user',
          content: query,
          timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
        };
        setMessages(prev => [...prev, userMessage]);
        setInput('');
        setIsLoading(true);
        
        getMentorResponse(query)
          .then(aiResponseText => {
            const aiMessage: Message = {
              role: 'ai',
              content: aiResponseText,
              timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
            };
            setMessages(prev => [...prev, aiMessage]);
            setIsLoading(false);
          })
          .catch(error => {
            console.error('Error getting AI response:', error);
            const errorMessage: Message = {
              role: 'ai',
              content: 'I apologize, but I encountered an error processing your request. Please try again or rephrase your question.',
              timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
            };
            setMessages(prev => [...prev, errorMessage]);
            setIsLoading(false);
          });
      }
    }, 100);
  };

  return (
    <div className="h-[calc(100vh-10rem)] flex flex-col gap-6">
      <div className="flex items-center justify-between flex-shrink-0">
        <div>
          <h2 className="text-2xl font-bold text-white flex items-center gap-2">
            AI Trading Mentor <Sparkles className="w-5 h-5 text-orange-500" />
          </h2>
        </div>
        <div className="flex gap-2">
           <button className="flex items-center gap-2 px-3 py-1.5 bg-zinc-900 border border-zinc-800 text-xs text-zinc-300 rounded-lg hover:bg-zinc-800 transition-colors">
             <History className="w-3.5 h-3.5" /> View Analysis History
           </button>
        </div>
      </div>

      <div className="flex-1 grid grid-cols-1 lg:grid-cols-4 gap-6 min-h-0">
        {/* Chat Area */}
        <div className="lg:col-span-3 flex flex-col bg-[#111114] border border-zinc-800 rounded-xl shadow-2xl min-h-0">
          <div ref={scrollRef} className="flex-1 overflow-y-auto p-6 space-y-6 min-h-0">
            {messages.map((m, i) => (
              <div key={i} className={`flex gap-4 ${m.role === 'user' ? 'flex-row-reverse' : ''}`}>
                <div className={`w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 ${
                  m.role === 'ai' ? 'bg-orange-600' : 'bg-zinc-700'
                }`}>
                  {m.role === 'ai' ? <Bot className="w-5 h-5 text-white" /> : <User className="w-5 h-5 text-white" />}
                </div>
                <div className={`max-w-[80%] space-y-1 ${m.role === 'user' ? 'text-right' : ''}`}>
                  <div className={`p-4 rounded-2xl text-sm leading-relaxed ${
                    m.role === 'ai' 
                      ? 'bg-zinc-900 border border-zinc-800 text-zinc-300' 
                      : 'bg-orange-600 text-white shadow-lg shadow-orange-900/20'
                  }`}>
                    <div className="prose prose-invert prose-sm max-w-none">
                      {m.content.split('\n').map((line, idx) => (
                        <p key={idx}>{line}</p>
                      ))}
                    </div>
                  </div>
                  <span className="text-[10px] text-zinc-500 font-medium px-1 uppercase">{m.timestamp}</span>
                </div>
              </div>
            ))}
            {isLoading && (
              <div className="flex gap-4">
                <div className="w-8 h-8 rounded-full bg-orange-600 flex items-center justify-center flex-shrink-0 animate-pulse">
                  <Bot className="w-5 h-5 text-white" />
                </div>
                <div className="p-4 rounded-2xl bg-zinc-900 border border-zinc-800 flex items-center gap-2">
                  <span className="w-2 h-2 bg-zinc-500 rounded-full animate-bounce [animation-delay:-0.3s]"></span>
                  <span className="w-2 h-2 bg-zinc-500 rounded-full animate-bounce [animation-delay:-0.15s]"></span>
                  <span className="w-2 h-2 bg-zinc-500 rounded-full animate-bounce"></span>
                </div>
              </div>
            )}
          </div>

          <div className="p-4 bg-zinc-900/50 border-t border-zinc-800 flex-shrink-0">
            <div className="relative flex items-center">
              <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && !isLoading && handleSend()}
                placeholder="Ask about your strategy, risk levels, or market trends..."
                className="w-full bg-zinc-900 border border-zinc-800 rounded-xl py-3 pl-4 pr-14 text-sm text-white placeholder:text-zinc-500 focus:outline-none focus:border-orange-500 focus:ring-1 focus:ring-orange-500 transition-all"
              />
              <button 
                onClick={handleSend}
                disabled={!input.trim() || isLoading}
                className="absolute right-2 p-2 bg-orange-600 text-white rounded-lg hover:bg-orange-700 disabled:opacity-50 disabled:cursor-not-allowed transition-all shadow-md shadow-orange-900/40"
              >
                <Send className="w-4 h-4" />
              </button>
            </div>
            <p className="text-[10px] text-center text-zinc-500 mt-2">
              AI insights are for informational purposes only and do not constitute financial advice.
            </p>
          </div>
        </div>

        {/* Knowledge Panel */}
        <div className="flex flex-col gap-6">
          <div className="bg-[#111114] border border-zinc-800 rounded-xl p-5">
            <h3 className="text-xs font-bold text-white uppercase tracking-widest mb-4">Quick Analysis</h3>
            <div className="space-y-3">
               {[
                 { label: "Explain my last 5 trades", icon: <AlertCircle className="w-4 h-4 text-blue-400" /> },
                 { label: "Why did strategy underperform today?", icon: <TrendingUp className="w-4 h-4 text-red-400" /> },
                 { label: "Analyze drawdown in January", icon: <AlertCircle className="w-4 h-4 text-orange-400" /> },
                 { label: "Suggest LSTM hyperparameters", icon: <Sparkles className="w-4 h-4 text-purple-400" /> },
                 { label: "Compare RF vs XGBoost performance", icon: <BarChart4 className="w-4 h-4 text-emerald-400" /> },
                 { label: "Check feature importance changes", icon: <TrendingUp className="w-4 h-4 text-yellow-400" /> }
               ].map((item, idx) => (
                 <button 
                  key={idx}
                  onClick={() => handleQuickAction(item.label)}
                  className="w-full flex items-center gap-3 p-2.5 bg-zinc-900/50 border border-zinc-800 rounded-lg text-xs text-left text-zinc-400 hover:text-white hover:border-orange-500/50 transition-all group"
                >
                  {item.icon}
                  <span className="group-hover:text-orange-500 transition-colors text-[11px]">{item.label}</span>
                 </button>
               ))}
            </div>
          </div>

          <div className="bg-gradient-to-br from-orange-600/10 to-transparent border border-orange-500/10 rounded-xl p-5 flex-1 flex flex-col">
            <h3 className="text-xs font-bold text-white uppercase tracking-widest mb-4">RAG Context</h3>
            <div className="space-y-3 flex-1">
              <p className="text-xs text-zinc-400 leading-relaxed italic">
                "System is referencing 247 quantitative trading papers, 30 days of market data, and your last 1,250 trades."
              </p>
              <div className="pt-2 border-t border-zinc-800">
                <p className="text-[10px] font-bold text-zinc-500 mb-2 uppercase">Active Knowledge Base</p>
                <div className="space-y-2">
                  <div className="flex items-center justify-between text-[10px]">
                    <span className="text-zinc-400">Trading Papers</span>
                    <span className="text-orange-400 font-mono font-bold">247</span>
                  </div>
                  <div className="flex items-center justify-between text-[10px]">
                    <span className="text-zinc-400">Market Reports</span>
                    <span className="text-emerald-400 font-mono font-bold">89</span>
                  </div>
                  <div className="flex items-center justify-between text-[10px]">
                    <span className="text-zinc-400">Strategy Backtests</span>
                    <span className="text-blue-400 font-mono font-bold">34</span>
                  </div>
                </div>
              </div>
              <div className="pt-2 border-t border-zinc-800">
                <p className="text-[10px] font-bold text-zinc-500 mb-2 uppercase">Recent Retrieval</p>
                <ul className="text-[10px] text-orange-400 space-y-1.5">
                  <li className="flex items-start gap-1.5">
                    <span className="text-orange-500 mt-0.5">•</span>
                    <span className="hover:text-orange-300 cursor-pointer">LSTM for Price Prediction (Arxiv 2023)</span>
                  </li>
                  <li className="flex items-start gap-1.5">
                    <span className="text-orange-500 mt-0.5">•</span>
                    <span className="hover:text-orange-300 cursor-pointer">Fed FOMC Minutes - Jan 2026</span>
                  </li>
                  <li className="flex items-start gap-1.5">
                    <span className="text-orange-500 mt-0.5">•</span>
                    <span className="hover:text-orange-300 cursor-pointer">Your Trading Log: Last 7 days</span>
                  </li>
                </ul>
              </div>
            </div>
            <div className="mt-auto pt-4 border-t border-orange-500/10">
              <button className="w-full py-2 bg-orange-600/10 hover:bg-orange-600/20 text-orange-400 text-[10px] font-bold rounded-lg transition-all uppercase tracking-widest">
                View Full Knowledge Base
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default TradingMentor;
