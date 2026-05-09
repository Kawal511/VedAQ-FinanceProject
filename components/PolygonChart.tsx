import React, { useEffect, useRef, useState } from 'react';
import { createChart, ColorType, CandlestickSeries, HistogramSeries, LineSeries, IChartApi, ISeriesApi, CandlestickData, HistogramData } from 'lightweight-charts';
import { marketService } from '../services/marketService';
import { IndicatorConfig, isOverlayIndicator, calculateIndicatorData } from '../lib/indicators';

interface PolygonChartProps {
    ticker: string;
    indicators?: IndicatorConfig[];
}

const PolygonChart: React.FC<PolygonChartProps> = ({ ticker, indicators = [] }) => {
    const chartContainerRef = useRef<HTMLDivElement>(null);
    const chartRef = useRef<IChartApi | null>(null);
    const seriesRefs = useRef<Map<string, ISeriesApi<any>[]>>(new Map());
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);

    useEffect(() => {
        if (!chartContainerRef.current) return;

        const container = chartContainerRef.current;
        let chart: IChartApi | null = null;

        const initChart = async () => {
            setLoading(true);
            setError(null);

            try {
                if (container.clientWidth === 0 || container.clientHeight === 0) {
                    await new Promise(r => setTimeout(r, 100));
                }

                chart = createChart(container, {
                    layout: {
                        background: { type: ColorType.Solid, color: '#0a0a0b' },
                        textColor: '#d1d1d1',
                    },
                    grid: {
                        vertLines: { color: '#1a1a1c' },
                        horzLines: { color: '#1a1a1c' },
                    },
                    width: container.clientWidth || 800,
                    height: container.clientHeight || 500,
                    timeScale: {
                        borderColor: '#27272a',
                        timeVisible: true,
                    },
                });
                chartRef.current = chart;

                // 1. Price Series
                const candleSeries = chart.addSeries(CandlestickSeries, {
                    upColor: '#10b981',
                    downColor: '#ef4444',
                    borderVisible: false,
                    wickUpColor: '#10b981',
                    wickDownColor: '#ef4444',
                });

                const volumeSeries = chart.addSeries(HistogramSeries, {
                    color: '#3b82f6',
                    priceFormat: { type: 'volume' },
                    priceScaleId: '', // overlay
                });

                volumeSeries.priceScale().applyOptions({
                    scaleMargins: { top: 0.8, bottom: 0 },
                });

                const data = await marketService.getHistory(ticker);

                if (data && data.ohlcv && data.ohlcv.length > 0) {
                    const timestamps = data.ohlcv.map((bar: any) => bar.time);
                    const prices = data.ohlcv.map((bar: any) => bar.close);

                    const candles: CandlestickData[] = data.ohlcv.map((bar: any) => ({
                        time: (bar.time / 1000) as any,
                        open: bar.open,
                        high: bar.high,
                        low: bar.low,
                        close: bar.close,
                    }));

                    const volumes: HistogramData[] = data.ohlcv.map((bar: any) => ({
                        time: (bar.time / 1000) as any,
                        value: bar.volume,
                        color: bar.close >= bar.open ? 'rgba(16, 185, 129, 0.3)' : 'rgba(239, 68, 68, 0.3)',
                    }));

                    candleSeries.setData(candles);
                    volumeSeries.setData(volumes);

                    // 2. Indicators Logic
                    let nextPaneIndex = 1;

                    indicators.forEach(ind => {
                        const isOverlay = isOverlayIndicator(ind.type);
                        const pane = isOverlay ? 0 : nextPaneIndex++;

                        if (ind.type === 'MACD') {
                            const macdData = calculateIndicatorData('MACD', prices, timestamps, ind.params, data.ohlcv) as any;

                            const histSeries = chart!.addSeries(HistogramSeries, {
                                color: ind.color,
                                pane: pane as any,
                                priceFormat: { type: 'volume' },
                                title: `${ind.type} Hist`
                            } as any);
                            const lineSeries = chart!.addSeries(LineSeries, {
                                color: '#3b82f6',
                                lineWidth: 2,
                                pane: pane as any,
                                title: `${ind.type}`
                            } as any);
                            const signalSeries = chart!.addSeries(LineSeries, {
                                color: '#f59e0b',
                                lineWidth: 2,
                                pane: pane as any,
                                title: `Signal`
                            } as any);

                            histSeries.setData(macdData.histogram);
                            lineSeries.setData(macdData.macd);
                            signalSeries.setData(macdData.signal);
                            seriesRefs.current.set(ind.id, [histSeries, lineSeries, signalSeries]);
                        } else {
                            const lineData = calculateIndicatorData(ind.type, prices, timestamps, ind.params, data.ohlcv) as any[];
                            const series = chart!.addSeries(LineSeries, {
                                color: ind.color,
                                lineWidth: 2,
                                pane: pane as any,
                                title: `${ind.type} (${ind.params.period || ''})`
                            } as any);
                            series.setData(lineData);
                            seriesRefs.current.set(ind.id, [series]);
                        }
                    });

                    chart.timeScale().fitContent();

                    // 3. Synchronization (Crosshair & TimeScale)
                    // Lightweight Charts handles pane synchronization automatically if they share the same chart instance and timeScale.
                } else {
                    setError('Market Data Unavailable from yfinance');
                }
            } catch (err) {
                console.error('PolygonChart Error:', err);
                setError('Engine Error: Check console for logs');
            } finally {
                setLoading(false);
            }
        };

        initChart();

        const handleResize = () => {
            if (chart && container) {
                chart.applyOptions({ width: container.clientWidth, height: container.clientHeight });
            }
        };

        window.addEventListener('resize', handleResize);

        return () => {
            window.removeEventListener('resize', handleResize);
            if (chart) chart.remove();
            seriesRefs.current.clear();
        };
    }, [ticker, indicators]);

    return (
        <div className="w-full h-full relative bg-[#0a0a0b]">
            {loading && (
                <div className="absolute inset-0 z-50 flex items-center justify-center bg-[#0a0a0b]/80">
                    <div className="w-8 h-8 border-4 border-blue-500/20 border-t-blue-500 rounded-full animate-spin" />
                </div>
            )}
            {error && !loading && (
                <div className="absolute inset-0 z-50 flex items-center justify-center bg-[#0a0a0b] p-6 text-center">
                    <div className="max-w-xs">
                        <h3 className="text-red-500 font-bold mb-2 text-xs">DIAGNOSTIC ERROR</h3>
                        <p className="text-zinc-500 text-[10px] mb-4">{error}</p>
                    </div>
                </div>
            )}
            <div ref={chartContainerRef} className="w-full h-full" />
        </div>
    );
};

export default PolygonChart;
