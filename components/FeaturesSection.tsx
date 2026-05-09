
import React from 'react'
import { Card, CardContent } from './ui/card'
import { Shield, Users, Zap, BarChart3, Clock, LineChart } from 'lucide-react'
import { motion } from 'framer-motion'
import { cn } from '../lib/utils'

export function FeaturesSection() {
    return (
        <section className="bg-black py-16 md:py-32 overflow-hidden">
            <div className="mx-auto max-w-3xl lg:max-w-5xl px-6">
                <div className="relative">
                    <div className="relative z-10 grid grid-cols-6 gap-3">
                        {/* CARD 1: Real-Time Market Data */}
                        <Card className="relative col-span-full flex overflow-hidden lg:col-span-2 bg-zinc-900/50 border-zinc-800 group border-beam-container">
                            <div className="border-beam-animation opacity-30 group-hover:opacity-100 transition-opacity duration-700" />
                            
                            <CardContent className="relative m-auto size-fit pt-6 z-10">
                                <motion.div
                                    animate={{
                                        y: [0, -8, 0],
                                    }}
                                    transition={{
                                        duration: 4,
                                        repeat: Infinity,
                                        ease: "easeInOut",
                                    }}
                                    className="flex flex-col items-center"
                                >
                                    <motion.div 
                                        className="absolute inset-0 bg-orange-500/10 rounded-full blur-3xl"
                                        animate={{
                                            scale: [0.8, 1.3, 0.8],
                                            opacity: [0.2, 0.5, 0.2],
                                        }}
                                        transition={{
                                            duration: 3,
                                            repeat: Infinity,
                                            ease: "easeInOut",
                                        }}
                                    />
                                    
                                    <div className="relative flex h-24 w-56 items-center">
                                        <motion.svg 
                                            className="text-orange-500/20 absolute inset-0 size-full" 
                                            viewBox="0 0 254 104" 
                                            fill="none" 
                                            xmlns="http://www.w3.org/2000/svg"
                                            animate={{
                                                scale: [1, 1.05, 1],
                                            }}
                                            transition={{
                                                duration: 5,
                                                repeat: Infinity,
                                                ease: "easeInOut",
                                            }}
                                        >
                                            <path
                                                d="M112.891 97.7022C140.366 97.0802 171.004 94.6715 201.087 87.5116C210.43 85.2881 219.615 82.6412 228.284 78.2473C232.198 76.3179 235.905 73.9942 239.348 71.3124C241.85 69.2557 243.954 66.7571 245.555 63.9408C249.34 57.3235 248.281 50.5341 242.498 45.6109C239.033 42.7237 235.228 40.2703 231.169 38.3054C219.443 32.7209 207.141 28.4382 194.482 25.534C184.013 23.1927 173.358 21.7755 162.64 21.2989C161.376 21.3512 160.113 21.181 158.908 20.796C158.034 20.399 156.857 19.1682 156.962 18.4535C157.115 17.8927 157.381 17.3689 157.743 16.9139C158.104 16.4588 158.555 16.0821 159.067 15.8066C160.14 15.4683 161.274 15.3733 162.389 15.5286C179.805 15.3566 196.626 18.8373 212.998 24.462C220.978 27.2494 228.798 30.4747 236.423 34.1232C240.476 36.1159 244.202 38.7131 247.474 41.8258C254.342 48.2578 255.745 56.9397 251.841 65.4892C249.793 69.8582 246.736 73.6777 242.921 76.6327C236.224 82.0192 228.522 85.4602 220.502 88.2924C205.017 93.7847 188.964 96.9081 172.738 99.2109C153.442 101.949 133.993 103.478 114.506 103.79C91.1468 104.161 67.9334 102.97 45.1169 97.5831C36.0094 95.5616 27.2626 92.1655 19.1771 87.5116C13.839 84.5746 9.1557 80.5802 5.41318 75.7725C-0.54238 67.7259 -1.13794 59.1763 3.25594 50.2827C5.82447 45.3918 9.29572 41.0315 13.4863 37.4319C24.2989 27.5721 37.0438 20.9681 50.5431 15.7272C68.1451 8.8849 86.4883 5.1395 105.175 2.83669C129.045 0.0992292 153.151 0.134761 177.013 2.94256C197.672 5.23215 218.04 9.01724 237.588 16.3889C240.089 17.3418 242.498 18.5197 244.933 19.6446C246.627 20.4387 247.725 21.6695 246.997 23.615C246.455 25.1105 244.814 25.5605 242.63 24.5811C230.322 18.9961 217.233 16.1904 204.117 13.4376C188.761 10.3438 173.2 8.36665 157.558 7.52174C129.914 5.70776 102.154 8.06792 75.2124 14.5228C60.6177 17.8788 46.5758 23.2977 33.5102 30.6161C26.6595 34.3329 20.4123 39.0673 14.9818 44.658C12.9433 46.8071 11.1336 49.1622 9.58207 51.6855C4.87056 59.5336 5.61172 67.2494 11.9246 73.7608C15.2064 77.0494 18.8775 79.925 22.8564 82.3236C31.6176 87.7101 41.3848 90.5291 51.3902 92.5804C70.6068 96.5773 90.0219 97.7419 112.891 97.7022Z"
                                                fill="currentColor"
                                            />
                                        </motion.svg>
                                        <motion.span 
                                            className="mx-auto block w-fit text-3xl font-bold bg-gradient-to-r from-orange-400 to-orange-600 bg-clip-text text-transparent"
                                            animate={{
                                                filter: ["brightness(1)", "brightness(2)", "brightness(1)"],
                                                scale: [1, 1.1, 1],
                                            }}
                                            transition={{
                                                duration: 1.5,
                                                repeat: Infinity,
                                                ease: "easeInOut",
                                            }}
                                        >
                                            Live
                                        </motion.span>
                                    </div>
                                    <h2 className="mt-6 text-center text-xl font-bold text-white uppercase tracking-tight">Real-Time Market Data</h2>
                                    <p className="mt-2 text-center text-xs text-zinc-500 max-w-[200px] mx-auto">
                                        Live price movements powered by licensed market feeds. Track intraday performance with accurate charts.
                                    </p>
                                </motion.div>
                            </CardContent>
                        </Card>

                        {/* CARD 2: Secure by Design */}
                        <Card className="relative col-span-full overflow-hidden sm:col-span-3 lg:col-span-2 bg-zinc-900/50 border-zinc-800 border-beam-container group">
                            <div className="border-beam-animation opacity-0 group-hover:opacity-60 transition-opacity duration-700" />
                            <CardContent className="pt-8 text-center flex flex-col items-center">
                                <div className="relative mx-auto flex aspect-square size-24 rounded-full border border-orange-500/20 bg-orange-500/5 mb-6">
                                    <Shield className="m-auto size-10 text-orange-500" strokeWidth={1.5} />
                                </div>
                                <h2 className="text-lg font-bold text-white uppercase tracking-tight">Secure by Design</h2>
                                <p className="mt-2 text-xs text-zinc-500">
                                    Market data is sourced from trusted providers and displayed securely. Your analysis remains safe and fast.
                                </p>
                            </CardContent>
                        </Card>

                        {/* CARD 3: Faster than Market */}
                        <Card className="relative col-span-full overflow-hidden sm:col-span-3 lg:col-span-2 bg-zinc-900/50 border-zinc-800 border-beam-container group">
                            <div className="border-beam-animation opacity-0 group-hover:opacity-60 transition-opacity duration-700" />
                            <CardContent className="pt-8 text-center flex flex-col items-center justify-between h-full">
                                <div>
                                    <div className="relative mx-auto flex aspect-square size-24 rounded-full border border-orange-500/20 bg-orange-500/5 mb-6">
                                        <Zap className="m-auto size-10 text-orange-500" strokeWidth={1.5} />
                                    </div>
                                    <h2 className="text-lg font-bold text-white uppercase tracking-tight">Faster Than the Market</h2>
                                    <p className="mt-2 text-xs text-zinc-500">
                                        Optimized chart rendering and lightweight APIs ensure instant updates without lag.
                                    </p>
                                </div>
                                <div className="mt-4 px-3 py-1 bg-zinc-800 rounded text-[10px] font-bold text-orange-500 uppercase tracking-widest border border-zinc-700">
                                    Avg load: &lt; 200ms
                                </div>
                            </CardContent>
                        </Card>

                        {/* CARD 4: Multi-Timeframe Analysis */}
                        <Card className="relative col-span-full overflow-hidden lg:col-span-3 bg-zinc-900/50 border-zinc-800 border-beam-container group">
                            <div className="border-beam-animation opacity-0 group-hover:opacity-60 transition-opacity duration-700" />
                            <CardContent className="grid pt-8 sm:grid-cols-2">
                                <div className="relative z-10 flex flex-col justify-between space-y-12 lg:space-y-6">
                                    <div className="relative flex aspect-square size-12 rounded-full border border-orange-500/20 bg-orange-500/5">
                                        <Clock className="m-auto size-5 text-orange-500" strokeWidth={1.5} />
                                    </div>
                                    <div className="space-y-2">
                                        <h2 className="text-lg font-bold text-white uppercase tracking-tight">Analyze Any Timeframe</h2>
                                        <p className="text-xs text-zinc-500 leading-relaxed">
                                            Switch seamlessly between 1D, 1W, 1M, 1Y, and ALL views to understand trends and long-term growth.
                                        </p>
                                    </div>
                                </div>
                                <div className="rounded-tl-xl relative -mb-6 -mr-6 mt-6 h-fit border-l border-t border-zinc-800 p-6 bg-zinc-900/80 sm:ml-6">
                                    <div className="flex gap-2 mb-4">
                                        {['1D', '1W', '1M', '1Y', 'ALL'].map(t => (
                                            <span key={t} className={`text-[10px] font-bold px-2 py-1 rounded ${t === '1D' ? 'bg-orange-600 text-white' : 'bg-zinc-800 text-zinc-500'}`}>{t}</span>
                                        ))}
                                    </div>
                                    <div className="h-20 w-full bg-gradient-to-t from-orange-500/5 to-transparent border-b border-zinc-800"></div>
                                </div>
                            </CardContent>
                        </Card>

                        {/* CARD 5: Interactive Charts */}
                        <Card className="relative col-span-full overflow-hidden lg:col-span-3 bg-zinc-900/50 border-zinc-800 border-beam-container group">
                            <div className="border-beam-animation opacity-0 group-hover:opacity-60 transition-opacity duration-700" />
                            <CardContent className="grid pt-8 sm:grid-cols-2">
                                <div className="relative z-10 flex flex-col justify-between space-y-12 lg:space-y-6">
                                    <div className="relative flex aspect-square size-12 rounded-full border border-orange-500/20 bg-orange-500/5">
                                        <LineChart className="m-auto size-5 text-orange-500" strokeWidth={1.5} />
                                    </div>
                                    <div className="space-y-2">
                                        <h2 className="text-lg font-bold text-white uppercase tracking-tight">Interactive Charts</h2>
                                        <p className="text-xs text-zinc-500 leading-relaxed">
                                            Candlestick and line charts with zoom, pan, and built-in technical indicators for smarter decision-making.
                                        </p>
                                    </div>
                                </div>
                                <div className="relative mt-6 sm:-my-6 sm:-mr-6 border-l border-zinc-800 bg-zinc-950/50 p-6">
                                    <div className="h-full flex flex-col justify-center space-y-4">
                                        <div className="h-2 w-full bg-zinc-800 rounded-full overflow-hidden">
                                            <motion.div 
                                                className="h-full bg-gradient-to-r from-orange-500 to-orange-600"
                                                animate={{ width: ['20%', '60%', '40%', '80%'] }}
                                                transition={{ duration: 4, repeat: Infinity }}
                                            />
                                        </div>
                                        <div className="h-2 w-3/4 bg-zinc-800 rounded-full overflow-hidden">
                                            <motion.div 
                                                className="h-full bg-gradient-to-r from-orange-500 to-orange-600"
                                                animate={{ width: ['40%', '20%', '90%', '50%'] }}
                                                transition={{ duration: 5, repeat: Infinity, delay: 1 }}
                                            />
                                        </div>
                                        <div className="h-2 w-1/2 bg-zinc-800 rounded-full overflow-hidden">
                                            <motion.div 
                                                className="h-full bg-gradient-to-r from-orange-500 to-orange-600"
                                                animate={{ width: ['60%', '80%', '10%', '30%'] }}
                                                transition={{ duration: 6, repeat: Infinity, delay: 2 }}
                                            />
                                        </div>
                                    </div>
                                </div>
                            </CardContent>
                        </Card>

                        {/* CARD 6: Investor-Focused Design */}
                        <Card className="relative col-span-full overflow-hidden lg:col-span-6 bg-zinc-900/50 border-zinc-800 border-beam-container group">
                            <div className="border-beam-animation opacity-0 group-hover:opacity-40 transition-opacity duration-1000" />
                            <CardContent className="grid pt-10 sm:grid-cols-2 gap-8">
                                <div className="relative z-10 flex flex-col justify-center space-y-4">
                                    <div className="flex items-center gap-3">
                                        <div className="relative flex aspect-square size-10 rounded-full border border-orange-500/20 bg-orange-500/5">
                                            <Users className="m-auto size-5 text-orange-500" strokeWidth={1.5} />
                                        </div>
                                        <h2 className="text-2xl font-bold text-white uppercase tracking-tight">Built for Investors</h2>
                                    </div>
                                    <p className="text-sm text-zinc-400 leading-relaxed">
                                        Clean UI inspired by Groww-style dashboards, designed to help students, traders, and analysts understand markets better.
                                    </p>
                                    <div className="flex gap-2 pt-4">
                                        {['Students', 'Traders', 'Analysts'].map(tag => (
                                            <span key={tag} className="text-[10px] font-bold px-3 py-1 rounded-full border border-zinc-800 text-zinc-500 uppercase tracking-widest">{tag}</span>
                                        ))}
                                    </div>
                                </div>
                                <div className="relative flex items-center justify-center">
                                    <div className="grid grid-cols-2 gap-4 w-full">
                                        <div className="p-4 rounded-xl bg-zinc-950 border border-zinc-800 flex flex-col items-center">
                                            <BarChart3 className="w-8 h-8 text-orange-500 mb-2" />
                                            <span className="text-xs font-bold text-white">Market Depth</span>
                                        </div>
                                        <div className="p-4 rounded-xl bg-zinc-950 border border-zinc-800 flex flex-col items-center">
                                            <Shield className="w-8 h-8 text-orange-500 mb-2" />
                                            <span className="text-xs font-bold text-white">Verified Data</span>
                                        </div>
                                    </div>
                                </div>
                            </CardContent>
                        </Card>
                    </div>
                </div>
            </div>
        </section>
    )
}
