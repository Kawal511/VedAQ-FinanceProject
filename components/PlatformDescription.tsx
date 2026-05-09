
import React, { useState, useEffect, useRef, useCallback } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { TrendingUp, Sparkles } from "lucide-react";

// --- Configuration ---
const SCRAMBLE_SPEED = 10;
const CYCLES_PER_LETTER = 3;
const CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ!@#$%^&*()_+";

interface WordProps {
  children: string;
  isDimmed: boolean;
  isHighlightable: boolean;
  onHoverStart: () => void;
  onHoverEnd: () => void;
}

const Word = ({
  children,
  isDimmed,
  isHighlightable,
  onHoverStart,
  onHoverEnd,
}: WordProps) => {
  const [displayText, setDisplayText] = useState(children);
  const [isHovered, setIsHovered] = useState(false);
  const intervalRef = useRef<ReturnType<typeof setInterval> | null>(null);

  useEffect(() => {
    return () => {
      if (intervalRef.current) clearInterval(intervalRef.current);
    };
  }, []);

  const scramble = useCallback(() => {
    let pos = 0;
    if (intervalRef.current) clearInterval(intervalRef.current);

    intervalRef.current = setInterval(() => {
      const scrambled = children
        .split("")
        .map((char, index) => {
          if (pos / CYCLES_PER_LETTER > index) return char;
          const randomChar = CHARS[Math.floor(Math.random() * CHARS.length)];
          return randomChar;
        })
        .join("");

      setDisplayText(scrambled);
      pos++;

      if (pos >= children.length * CYCLES_PER_LETTER) {
        if (intervalRef.current) clearInterval(intervalRef.current);
        setDisplayText(children);
      }
    }, SCRAMBLE_SPEED);
  }, [children]);

  const stopScramble = useCallback(() => {
    if (intervalRef.current) clearInterval(intervalRef.current);
    setDisplayText(children);
  }, [children]);

  const handleMouseEnter = () => {
    if (isHighlightable) {
      setIsHovered(true);
      onHoverStart();
      scramble();
    }
  };

  const handleMouseLeave = () => {
    if (isHighlightable) {
      setIsHovered(false);
      onHoverEnd();
      stopScramble();
    }
  };

  return (
    <motion.span
      className={`
        relative inline-block font-mono font-medium whitespace-nowrap
        ${isHighlightable ? "cursor-pointer" : "cursor-default"}
      `}
      onMouseEnter={handleMouseEnter}
      onMouseLeave={handleMouseLeave}
      animate={{
        scale: isHovered ? 1.15 : 1,
        y: isHovered ? -6 : 0,
        opacity: isDimmed && !isHovered ? 0.3 : 1,
        filter: isDimmed && !isHovered ? "blur(2px)" : "blur(0px)",
        color: isHovered ? "#FFFFFF" : isHighlightable ? "#f59e0b" : "#e5e7eb",
        zIndex: isHovered ? 20 : 1,
      }}
      transition={{ type: "spring", stiffness: 300, damping: 20 }}
    >
      <AnimatePresence mode="wait">
        {isHovered && (
          <motion.span
            className="absolute -inset-2 rounded-lg bg-gradient-to-r from-orange-600 to-amber-500 z-[-1]"
            initial={{ opacity: 0, scale: 0.8 }}
            animate={{ opacity: 1, scale: 1 }}
            exit={{ opacity: 0, scale: 0.8 }}
            layoutId="hover-bg"
            style={{
              boxShadow:
                "0px 10px 30px -5px rgba(245, 158, 11, 0.5), 0px 8px 15px -6px rgba(217, 119, 6, 0.3)",
            }}
          />
        )}
      </AnimatePresence>

      <span className="relative z-10 px-1">{displayText}</span>

      <AnimatePresence>
        {isHovered && (
          <>
            <motion.span
              initial={{ scale: 0 }}
              animate={{ scale: 1 }}
              exit={{ scale: 0 }}
              className="absolute -top-1 -right-1 w-2 h-2 bg-amber-400 rounded-full z-20"
            />
            <motion.span
              initial={{ scale: 0 }}
              animate={{ scale: 1 }}
              exit={{ scale: 0 }}
              className="absolute -bottom-1 -left-1 w-2 h-2 bg-orange-400 rounded-full z-20"
            />
          </>
        )}
      </AnimatePresence>
    </motion.span>
  );
};

interface HyperTextProps {
  text: string;
  className?: string;
  highlightWords?: string[];
}

function HyperTextParagraph({
  text,
  className = "",
  highlightWords = [],
}: HyperTextProps) {
  const [isParagraphHovered, setIsParagraphHovered] = useState(false);

  const words = text.split(" ");

  const clean = (w: string) => w.toLowerCase().replace(/[^a-z0-9]/g, "");

  return (
    <div className={`leading-relaxed tracking-wide ${className}`}>
      {words.map((word, i) => {
        const isHighlightable = highlightWords.some(
          (hw) => clean(hw) === clean(word)
        );

        return (
          <React.Fragment key={i}>
            <Word
              isDimmed={isParagraphHovered}
              isHighlightable={isHighlightable}
              onHoverStart={() => setIsParagraphHovered(true)}
              onHoverEnd={() => setIsParagraphHovered(false)}
              children={word}
            />
            <span className="inline-block whitespace-pre"> </span>
          </React.Fragment>
        );
      })}
    </div>
  );
}

const PlatformDescription: React.FC = () => {
  const description =
    "Transform market data into profitable strategies using AI, machine learning, and quantitative research. Build algorithms visually or with Python, backtest on historical data, train multiple models, and deploy live with real-time portfolio monitoring. Optimize risk, automate execution, and discover alpha—all from one institutional-grade platform.";

  const highlightWords = [
    "profitable",
    "AI",
    "machine learning",
    "real-time portfolio",
    "multiple models",
    "Optimize risk",
    "institutional-grade",
    "hypertext",
    "optimize",
    "risk",
    "machine",
    "learning",
    "multiple",
    "models",
    "Python"
  ];

  return (
    <div className="relative min-h-[80vh] bg-black flex items-center justify-center p-6 md:p-12 overflow-hidden">
      {/* Background Grid */}
      <div
        className="absolute inset-0 opacity-[0.05]"
        style={{
          backgroundImage:
            "linear-gradient(rgba(245, 158, 11, 0.05) 1px, transparent 1px), linear-gradient(90deg, rgba(245, 158, 11, 0.05) 1px, transparent 1px)",
          backgroundSize: "80px 80px",
        }}
      />

      <motion.div
        initial={{ opacity: 0, y: 30 }}
        whileInView={{ opacity: 1, y: 0 }}
        viewport={{ once: true }}
        transition={{ duration: 1, ease: "easeOut" }}
        className="max-w-5xl w-full relative z-10"
      >
        <div className="flex justify-center mb-10">
          <motion.div 
            className="bg-zinc-900/50 backdrop-blur-xl border border-zinc-800 shadow-lg px-5 py-2 rounded-full flex items-center gap-3"
            initial={{ scale: 0.9, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            transition={{ delay: 0.3 }}
          >
            <Sparkles className="w-4 h-4 text-orange-500" />
            <span className="text-[10px] font-bold tracking-[0.2em] text-zinc-400 uppercase">
              Core Capabilities
            </span>
          </motion.div>
        </div>

        {/* The Card with Perimeter Border Beam Animation */}
        <div className="relative border-beam-container group rounded-[26px]">
          <div className="border-beam-animation opacity-40 group-hover:opacity-100 transition-opacity duration-1000" />
          
          <div className="relative bg-black border border-zinc-900/50 rounded-[24px] p-8 md:p-14 shadow-[0_0_50px_rgba(0,0,0,1)] overflow-hidden">
             {/* Subtle internal golden glow */}
            <div className="absolute top-0 left-0 w-full h-full bg-gradient-to-br from-orange-500/5 to-transparent pointer-events-none" />
            
            <HyperTextParagraph
              text={description}
              highlightWords={highlightWords}
              className="text-lg md:text-2xl text-zinc-300 font-light leading-[1.8]"
            />
          </div>
        </div>

        <motion.div
          initial={{ opacity: 0 }}
          whileInView={{ opacity: 1 }}
          viewport={{ once: true }}
          transition={{ delay: 0.8 }}
          className="flex flex-col items-center mt-12 gap-4"
        >
          <p className="text-center text-zinc-600 text-[10px] uppercase tracking-widest font-bold flex items-center gap-2">
            <TrendingUp className="w-4 h-4 text-orange-600" />
            Hover over highlighted keywords to decrypt
          </p>
        </motion.div>
      </motion.div>
    </div>
  );
};

export default PlatformDescription;
