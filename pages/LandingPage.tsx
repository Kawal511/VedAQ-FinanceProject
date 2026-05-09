
import React, { useState, useEffect } from 'react';
import { TubesBackground } from '../components/ui/neon-flow';
import PlatformDescription from '../components/PlatformDescription';
import { FeaturesSection } from '../components/FeaturesSection';
import DatabaseWithRestApi from '../components/ui/database-with-rest-api';
import { Marquee } from '../components/ui/marquee';
import { BentoPricing } from '../components/ui/bento-pricing';
import { Footer } from '../components/ui/modem-animated-footer';
import { cn } from '../lib/utils';
import { 
  ArrowRight, 
  Sparkles, 
  MousePointer2, 
  ChevronDown, 
  Play, 
  Shield, 
  CheckCircle2, 
  Server,
  Quote,
  TrendingUp,
  Twitter,
  Linkedin,
  Github,
  Mail
} from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';

interface LandingPageProps {
  onStart: () => void;
}

const testimonials = [
  {
    name: "Sarah K.",
    username: "Hedge Fund Manager",
    body: "Real-time execution is flawless. The low-latency data feeds are exactly what institutional traders need.",
    img: "https://images.unsplash.com/photo-1494790108377-be9c29b29330?w=100&h=100&fit=crop",
  },
  {
    name: "James W.",
    username: "Quant Analyst",
    body: "The ML backtesting module saved us weeks of manual work. Provisioning models is now a matter of minutes.",
    img: "https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=100&h=100&fit=crop",
  },
  {
    name: "Priya R.",
    username: "Active Trader",
    body: "Best-in-class UI for Indian markets. The TradingView integration is deep and very responsive.",
    img: "https://images.unsplash.com/photo-1573496359142-b8d87734a5a2?w=100&h=100&fit=crop",
  },
  {
    name: "Robert T.",
    username: "FinTech Product Lead",
    body: "Institutional power right in a web browser. No complex setups or local installations required.",
    img: "https://images.unsplash.com/photo-1500648767791-00dcc994a43e?w=100&h=100&fit=crop",
  },
  {
    name: "Anita M.",
    username: "Investment Strategist",
    body: "The AI Mentor is surprisingly sharp. It caught a risk violation in my backtest that I completely missed.",
    img: "https://images.unsplash.com/photo-1580489944761-15a19d654956?w=100&h=100&fit=crop",
  },
  {
    name: "David L.",
    username: "Strategy Builder",
    body: "Alpha discovery has never been easier. The Hypertext description lab is a game changer for research.",
    img: "https://images.unsplash.com/photo-1519085360753-af0119f7cbe7?w=100&h=100&fit=crop",
  },
];

const firstRow = testimonials.slice(0, testimonials.length / 2);
const secondRow = testimonials.slice(testimonials.length / 2);

interface TestimonialCardProps {
  img: string;
  name: string;
  username: string;
  body: string;
}

const TestimonialCard: React.FC<TestimonialCardProps> = ({
  img,
  name,
  username,
  body,
}) => {
  return (
    <figure
      className={cn(
        "relative w-72 cursor-pointer overflow-hidden rounded-xl border p-6 transition-all group border-beam-container",
        "border-zinc-800 bg-zinc-900/40 hover:bg-zinc-800/60",
      )}
    >
      <div className="border-beam-animation opacity-0 group-hover:opacity-100 transition-opacity duration-500" />

      <div className="relative z-10 flex flex-row items-center gap-3">
        <img className="rounded-full grayscale group-hover:grayscale-0 transition-all" width="40" height="40" alt="" src={img} />
        <div className="flex flex-col">
          <figcaption className="text-sm font-bold text-white uppercase tracking-tight">
            {name}
          </figcaption>
          <p className="text-[10px] font-bold text-zinc-500 uppercase tracking-widest">{username}</p>
        </div>
      </div>
      <blockquote className="relative z-10 mt-4 text-xs text-zinc-400 leading-relaxed italic">
        "{body}"
      </blockquote>
    </figure>
  );
};

const LandingPage: React.FC<LandingPageProps> = ({ onStart }) => {
  const [scrolled, setScrolled] = useState(false);

  useEffect(() => {
    const handleScroll = () => {
      setScrolled(window.scrollY > 20);
    };
    window.addEventListener('scroll', handleScroll);
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  const socialLinks = [
    { icon: <Twitter />, href: "#", label: "Twitter" },
    { icon: <Linkedin />, href: "#", label: "LinkedIn" },
    { icon: <Github />, href: "#", label: "GitHub" },
    { icon: <Mail />, href: "mailto:support@vedaq.ai", label: "Email" },
  ];

  const navLinks = [
    { label: "Data Explorer", href: "#" },
    { label: "Indicator Lab", href: "#" },
    { label: "ML Dashboard", href: "#" },
    { label: "Pricing", href: "#" },
    { label: "Documentation", href: "#" },
  ];

  const brandIcon = (
    <img 
      src="https://api.a0.dev/assets/image?text=minimalist%20grayscale%20swirl%20geometric%20leaf%20logo%20modern%20clean&aspect=1:1" 
      alt="VEDAQ Logo"
      className="w-full h-full object-contain filter brightness-110 drop-shadow-lg"
    />
  );

  return (
    <div className="w-full min-h-screen font-sans bg-[#000000] overflow-x-hidden overflow-y-auto scroll-smooth">
      <section className="relative min-h-screen flex items-center justify-center overflow-hidden">
        {/* Infinity Animation Background */}
        <div className="absolute inset-0 pointer-events-none" style={{ zIndex: 0 }}>
          <div className="absolute inset-0 flex items-center justify-center opacity-80">
            <div className="w-[180%] md:w-[140%] lg:w-[120%] h-full scale-110">
              <TubesBackground />
            </div>
          </div>
        </div>

        {/* Gradient Overlay for Text Readability */}
        <div className="absolute inset-0 bg-gradient-to-b from-black/40 via-transparent to-black/50 pointer-events-none" style={{ zIndex: 1 }} />

        <div className="relative z-10 flex flex-col w-full h-full min-h-screen">
          {/* Nav Bar Wrapper */}
          <div className={cn(
            "fixed top-0 left-0 right-0 z-[100] transition-all duration-300 pointer-events-none",
            scrolled ? "bg-black/80 backdrop-blur-md border-b border-zinc-800/50" : "bg-transparent"
          )}>
            <motion.nav 
              initial={{ opacity: 0, y: -20 }}
              animate={{ opacity: 1, y: 0 }}
              className={cn(
                "flex items-center justify-between px-8 max-w-7xl mx-auto w-full pointer-events-auto transition-all duration-300",
                scrolled ? "py-3" : "py-6"
              )}
            >
              <div className="flex items-center gap-10">
                <div className="flex items-center gap-3 group cursor-pointer" onClick={() => window.scrollTo({ top: 0, behavior: 'smooth' })}>
                  <div className={cn("relative p-1 transition-all duration-300", scrolled ? "w-7 h-7" : "w-9 h-9")}>
                    <img 
                      src="https://api.a0.dev/assets/image?text=minimalist%20grayscale%20swirl%20geometric%20leaf%20logo%20modern%20clean&aspect=1:1" 
                      alt="Logo"
                      className="w-full h-full object-contain filter grayscale group-hover:grayscale-0 transition-all duration-500 brightness-150"
                    />
                  </div>
                  <span className={cn("font-black tracking-tighter text-white uppercase transition-all duration-300", scrolled ? "text-lg" : "text-xl")}>VEDAQ</span>
                </div>
                
                <div className="hidden lg:flex items-center gap-6 text-[10px] font-bold uppercase tracking-widest text-zinc-400">
                  <button className="hover:text-white transition-colors flex items-center gap-1 group">
                    Platform <ChevronDown className="w-3.5 h-3.5 group-hover:translate-y-0.5 transition-transform" />
                  </button>
                  <button className="hover:text-white transition-colors flex items-center gap-1 group">
                    Features <ChevronDown className="w-3.5 h-3.5 group-hover:translate-y-0.5 transition-transform" />
                  </button>
                  <button className="hover:text-white transition-colors">Pricing</button>
                  <button className="hover:text-white transition-colors flex items-center gap-1 group">
                    Docs <ChevronDown className="w-3.5 h-3.5 group-hover:translate-y-0.5 transition-transform" />
                  </button>
                </div>
              </div>

              <div className="flex items-center gap-4">
                <button className="text-[10px] font-bold uppercase tracking-widest text-zinc-400 hover:text-white transition-colors px-4 py-2">
                  Log In
                </button>
                <button 
                  onClick={onStart}
                  className={cn(
                    "bg-orange-600 hover:bg-orange-500 text-white font-bold rounded-full transition-all shadow-lg shadow-orange-500/20 active:scale-95 flex items-center gap-2",
                    scrolled ? "px-4 py-1.5 text-[10px]" : "px-6 py-2.5 text-xs"
                  )}
                >
                  Enter Terminal <ArrowRight className="w-4 h-4" />
                </button>
              </div>
            </motion.nav>
          </div>

          {/* Hero Content - Centered with Flexbox */}
          <div className="flex-1 flex flex-col items-center justify-center text-center px-4 py-20 md:py-24">
            <div className="max-w-4xl space-y-8 pointer-events-auto">
                <motion.div
                  initial={{ opacity: 0, scale: 0.95 }}
                  animate={{ opacity: 1, scale: 1 }}
                  transition={{ duration: 0.8 }}
                  className="space-y-4"
                >
                  <div className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-orange-500/10 border border-orange-500/20 text-orange-400 text-xs font-bold uppercase tracking-[0.25em] mb-4">
                    <Sparkles className="w-3 h-3" /> ANALYZE. STRATEGIZE. EXECUTE.
                  </div>
                  <h1 className="text-5xl md:text-7xl font-extrabold tracking-tighter text-white leading-[1.1] drop-shadow-[0_0_30px_rgba(249,115,22,0.2)]">
                    Where Deep Research <br className="hidden" />
                    <span className="text-orange-500 italic inline-block mt-2">Meets Precision Execution.</span>
                  </h1>
                </motion.div>

                <motion.p 
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  transition={{ delay: 0.3, duration: 0.8 }}
                  className="text-zinc-400 text-lg md:text-xl max-w-2xl mx-auto leading-relaxed"
                >
                  VEDAQ is the ultimate fintech ecosystem, combining deep quantitative research 
                  with high-performance execution engines to deliver unmatched financial outcomes.
                </motion.p>

                <motion.div
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: 0.6, duration: 0.5 }}
                  className="flex flex-col sm:flex-row items-center justify-center gap-4"
                >
                  <button 
                    onClick={onStart}
                    className="w-full sm:w-auto bg-white text-black font-bold px-10 py-5 rounded-full transition-all hover:scale-105 active:scale-95 shadow-[0_0_50px_rgba(255,255,255,0.1)] flex items-center justify-center gap-2"
                  >
                    Get Started Free <ArrowRight className="w-5 h-5" />
                  </button>
                  <button className="w-full sm:w-auto px-10 py-5 rounded-full bg-zinc-900/50 border border-zinc-800 text-white font-bold hover:bg-zinc-800 transition-all flex items-center justify-center gap-2 group">
                    <Play className="w-4 h-4 fill-current group-hover:scale-110 transition-transform" /> Platform Tour
                  </button>
                </motion.div>

                <motion.div 
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  transition={{ delay: 1, duration: 1 }}
                  className="flex flex-wrap items-center justify-center gap-x-8 gap-y-4 pt-8 border-t border-zinc-800/50"
                >
                  <div className="flex items-center gap-2 text-[10px] font-bold text-zinc-500 uppercase tracking-widest">
                    <CheckCircle2 className="w-3.5 h-3.5 text-orange-500" /> High-Throughput Engine
                  </div>
                  <div className="flex items-center gap-2 text-[10px] font-bold text-zinc-500 uppercase tracking-widest">
                    <CheckCircle2 className="w-3.5 h-3.5 text-orange-500" /> Precision Execution
                  </div>
                  <div className="flex items-center gap-2 text-[10px] font-bold text-zinc-500 uppercase tracking-widest">
                    <Shield className="w-3.5 h-3.5 text-orange-500" /> Enterprise-Grade Security
                  </div>
                </motion.div>
              </div>
          </div>
        </div>
      </section>

      <PlatformDescription />

      <section className="bg-black py-24 md:py-32 relative overflow-hidden">
        <div className="absolute inset-0 bg-gradient-to-b from-orange-500/5 to-transparent pointer-events-none" />
        <div className="mx-auto max-w-7xl px-8 flex flex-col lg:flex-row items-center gap-16">
          <motion.div 
            initial={{ opacity: 0, x: -30 }}
            whileInView={{ opacity: 1, x: 0 }}
            viewport={{ once: true }}
            className="flex-1 space-y-8"
          >
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-orange-500/10 border border-orange-500/20 text-orange-500 text-[10px] font-bold uppercase tracking-widest">
              <Server className="w-3.5 h-3.5" /> Core Infrastructure
            </div>
            <h2 className="text-4xl md:text-6xl font-extrabold tracking-tighter text-white leading-[1.1]">
              Low-Latency <br />
              <span className="text-orange-500">API Connectivity</span>
            </h2>
            <p className="text-zinc-400 text-lg leading-relaxed max-w-xl">
              Sync your proprietary models with VEDAQ's high-performance backbone. 
              Built for speed, reliability, and precision.
            </p>
          </motion.div>
          
          <div className="flex-1 flex justify-center w-full relative group border-beam-container rounded-2xl p-1">
             <div className="border-beam-animation opacity-20 group-hover:opacity-100 transition-opacity duration-1000" />
            <div className="relative z-10 w-full flex justify-center">
              <DatabaseWithRestApi 
                lightColor="#f97316"
                title="VEDAQ GLOBAL LIQUIDITY NETWORK"
                circleText="VEDAQ"
                badgeTexts={{
                  first: "QUERY PRICE",
                  second: "POST SIGNAL",
                  third: "UPDATE WEIGHTS",
                  fourth: "CANCEL ORDER"
                }}
                buttonTexts={{
                  first: "VEDAQ Core Services",
                  second: "Real-Time Exchange Feed"
                }}
              />
            </div>
          </div>
        </div>
      </section>

      <FeaturesSection />

      <section className="bg-black py-24 border-t border-zinc-900/50">
        <div className="mx-auto max-w-7xl px-8 text-center mb-16">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            className="space-y-4"
          >
            <Quote className="w-8 h-8 text-orange-500 mx-auto opacity-50" />
            <h2 className="text-3xl md:text-5xl font-extrabold tracking-tighter text-white">
              Institutional Adoption <br className="hidden md:block" /> 
              at Global Scale
            </h2>
            <p className="text-zinc-500 max-w-2xl mx-auto uppercase text-[10px] font-bold tracking-[0.2em]">
              Validated by the world's most demanding quants
            </p>
          </motion.div>
        </div>

        <div className="relative flex flex-col items-center justify-center overflow-hidden">
          <Marquee pauseOnHover className="[--duration:40s]">
            {firstRow.map((review) => (
              <TestimonialCard 
                key={review.name} 
                img={review.img}
                name={review.name}
                username={review.username}
                body={review.body}
              />
            ))}
          </Marquee>
          <Marquee reverse pauseOnHover className="[--duration:40s] mt-4">
            {secondRow.map((review) => (
              <TestimonialCard 
                key={review.name} 
                img={review.img}
                name={review.name}
                username={review.username}
                body={review.body}
              />
            ))}
          </Marquee>

          <div className="pointer-events-none absolute inset-y-0 left-0 w-1/4 bg-gradient-to-r from-black"></div>
          <div className="pointer-events-none absolute inset-y-0 right-0 w-1/4 bg-gradient-to-l from-black"></div>
        </div>
      </section>

      <section className="bg-black py-24 md:py-32 relative overflow-hidden border-t border-zinc-900/50">
        <div
          aria-hidden="true"
          className={cn(
            'absolute inset-0 -z-10 size-full opacity-30',
            'bg-[radial-gradient(color-mix(in_oklab,white_20%,transparent)_1px,transparent_1px)]',
            'bg-[size:12px_12px]',
          )}
        />
        <div className="mx-auto max-w-5xl px-8">
          <div className="mx-auto mb-16 max-w-2xl text-center">
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              className="space-y-4"
            >
              <h2 className="text-4xl font-extrabold tracking-tight text-white lg:text-6xl">
                Scale Your Intelligence
              </h2>
              <p className="text-zinc-500 mt-4 text-sm md:text-base leading-relaxed">
                Choose the VEDAQ plan that matches your institutional requirements.
              </p>
            </motion.div>
          </div>
          <BentoPricing />
        </div>
      </section>
      
      <Footer 
        brandName="VEDAQ"
        brandDescription="Institutional-grade quantitative terminal powered by advanced ML models and high-throughput execution engines. Engineered for precision and alpha discovery."
        socialLinks={socialLinks}
        navLinks={navLinks}
        creatorName="VEDAQ LABS"
        creatorUrl="#"
        brandIcon={brandIcon}
      />
    </div>
  );
};

export default LandingPage;
