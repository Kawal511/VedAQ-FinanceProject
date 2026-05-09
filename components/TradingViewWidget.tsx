
import React, { useEffect, useRef, useMemo } from 'react';

declare global {
    interface Window {
        TradingView: any;
        tvWidget: any;
    }
}

interface TradingViewWidgetProps {
    ticker: string;
}

const TradingViewWidget: React.FC<TradingViewWidgetProps> = ({ ticker }) => {
    const containerRef = useRef<HTMLDivElement>(null);
    const widgetRef = useRef<any>(null);
    const widgetId = useMemo(() => `tv_chart_${Math.random().toString(36).substring(7)}`, []);

    useEffect(() => {
        let scriptLoaded = false;

        const initWidget = () => {
            // Clean up existing widget before creating new one
            if (widgetRef.current) {
                try {
                    widgetRef.current.remove();
                } catch (e) {
                    console.warn('Failed to remove widget:', e);
                }
                widgetRef.current = null;
            }

            const container = document.getElementById(widgetId);
            if (window.TradingView && container) {
                widgetRef.current = new window.TradingView.widget({
                    container_id: widgetId,
                    symbol: ticker,
                    interval: "D",
                    timezone: "Etc/UTC",
                    theme: "dark",
                    style: "1",
                    locale: "en",
                    autosize: true,
                    toolbar_bg: "#111114",
                    enable_publishing: false,
                    hide_side_toolbar: false, // Enable drawing tools
                    allow_symbol_change: false,
                    library_path: "https://s3.tradingview.com/tv.js",
                    backgroundColor: "#111114",
                    gridColor: "#27272a",
                    disabled_features: [
                        "header_symbol_search",
                        "legend_widget",
                        "display_market_status"
                    ],
                });
            }
        };

        if (window.TradingView) {
            initWidget();
        } else {
            const existingScript = document.querySelector('script[src="https://s3.tradingview.com/tv.js"]');
            
            if (existingScript) {
                // Script already loading or loaded
                existingScript.addEventListener('load', initWidget);
            } else {
                const script = document.createElement('script');
                script.src = 'https://s3.tradingview.com/tv.js';
                script.async = true;
                script.onload = () => {
                    scriptLoaded = true;
                    initWidget();
                };
                document.head.appendChild(script);
            }
        }

        return () => {
            // Cleanup on unmount
            if (widgetRef.current) {
                try {
                    widgetRef.current.remove();
                } catch (e) {
                    console.warn('Failed to remove widget on cleanup:', e);
                }
            }
        };
    }, [ticker, widgetId]);

    return (
        <div className="w-full h-full rounded-xl overflow-hidden border border-zinc-800/50 bg-[#0a0a0b]">
            <div id={widgetId} className="w-full h-full" />
        </div>
    );
};

export default TradingViewWidget;
