
"use client";
import React from "react";
import {
  TrendingUp,
  Twitter,
  Linkedin,
  Github,
  Mail,
} from "lucide-react";
import { cn } from "../../lib/utils";
import { motion } from "framer-motion";

interface FooterLink {
  label: string;
  href: string;
}

interface SocialLink {
  icon: React.ReactNode;
  href: string;
  label: string;
}

interface FooterProps {
  brandName?: string;
  brandDescription?: string;
  socialLinks?: SocialLink[];
  navLinks?: FooterLink[];
  creatorName?: string;
  creatorUrl?: string;
  brandIcon?: React.ReactNode;
  className?: string;
}

export const Footer = ({
  brandName = "VEDAQ",
  brandDescription = "Institutional-grade quantitative terminal powered by advanced ML models and high-throughput execution engines.",
  socialLinks = [],
  navLinks = [],
  creatorName,
  creatorUrl,
  brandIcon,
  className,
}: FooterProps) => {
  return (
    <section className={cn("relative w-full mt-0 overflow-hidden", className)}>
      <footer className="bg-[#000000] mt-20 relative border-t border-zinc-900 overflow-hidden">
        <div className="max-w-7xl flex flex-col justify-between mx-auto min-h-[35rem] sm:min-h-[40rem] relative p-4 py-10 z-10">
          
          <div className="flex flex-col mb-12 sm:mb-20 md:mb-0 w-full relative z-20">
            <div className="w-full flex flex-col items-center">
              <div className="space-y-2 flex flex-col items-center flex-1">
                <div className="flex items-center gap-2">
                  <span className="text-white text-3xl font-extrabold tracking-tighter uppercase">
                    {brandName}
                  </span>
                </div>
                <p className="text-zinc-500 font-medium text-center w-full max-w-sm sm:w-96 px-4 sm:px-0">
                  {brandDescription}
                </p>
              </div>

              {socialLinks.length > 0 && (
                <div className="flex mb-8 mt-6 gap-6 relative z-30">
                  {socialLinks.map((link, index) => (
                    <a
                      key={index}
                      href={link.href}
                      className="text-zinc-500 hover:text-orange-500 transition-all transform hover:scale-110"
                      target="_blank"
                      rel="noopener noreferrer"
                    >
                      <div className="w-6 h-6">
                        {link.icon}
                      </div>
                      <span className="sr-only">{link.label}</span>
                    </a>
                  ))}
                </div>
              )}

              {navLinks.length > 0 && (
                <div className="flex flex-wrap justify-center gap-6 text-xs font-bold uppercase tracking-widest text-zinc-500 max-w-full px-4 relative z-30">
                  {navLinks.map((link, index) => (
                    <a
                      key={index}
                      className="hover:text-white duration-300 transition-colors"
                      href={link.href}
                    >
                      {link.label}
                    </a>
                  ))}
                </div>
              )}
            </div>
          </div>

          <div className="mt-auto flex flex-col gap-4 items-center justify-between md:flex-row px-4 md:px-0 relative z-20 pb-8">
            <p className="text-[10px] font-bold uppercase tracking-widest text-zinc-600 text-center md:text-left">
              ©{new Date().getFullYear()} {brandName} QUANTITATIVE SYSTEMS. All rights reserved.
            </p>
            {creatorName && creatorUrl && (
              <nav className="flex gap-4">
                <a
                  href={creatorUrl}
                  target="_blank"
                  className="text-[10px] font-bold uppercase tracking-widest text-zinc-600 hover:text-white transition-colors duration-300"
                >
                  ENGINEERED BY {creatorName}
                </a>
              </nav>
            )}
          </div>
        </div>

        {/* Repositioned Large Background Text: Perfect Bottom Center */}
        <motion.div 
          initial={{ opacity: 0, y: 50 }}
          animate={{
            opacity: [0.3, 0.5, 0.3],
            scale: [1, 1.05, 1],
            y: 0
          }}
          transition={{
            duration: 8,
            repeat: Infinity,
            ease: "easeInOut"
          }}
          className="absolute left-0 right-0 bottom-[-5%] font-black tracking-tighter pointer-events-none select-none text-center z-0 filter drop-shadow-[0_0_50px_rgba(249,115,22,0.2)]"
          style={{
            fontSize: 'clamp(8rem, 28vw, 22rem)',
            lineHeight: '0.8',
            color: 'transparent',
            WebkitTextStroke: '2px rgba(249, 115, 22, 0.35)',
            backgroundImage: 'linear-gradient(to bottom, rgba(249, 115, 22, 0.2), transparent)',
            WebkitBackgroundClip: 'text',
            backgroundClip: 'text'
          }}
        >
          {brandName.toUpperCase()}
        </motion.div>

        {/* Bottom logo with orange glow */}
        <div className="absolute hover:border-orange-500/50 transition-all duration-500 drop-shadow-[0_0px_40px_rgba(249,115,22,0.3)] bottom-24 md:bottom-20 backdrop-blur-md rounded-3xl bg-zinc-900/60 left-1/2 border border-zinc-800 flex items-center justify-center p-5 -translate-x-1/2 z-10">
          <div className="w-12 sm:w-16 md:w-20 h-12 sm:h-16 md:h-20 bg-gradient-to-br from-zinc-800 to-black border border-zinc-700 rounded-2xl flex items-center justify-center shadow-2xl p-2 relative overflow-hidden">
            <motion.div 
               animate={{ opacity: [0.1, 0.5, 0.1] }}
               transition={{ duration: 3, repeat: Infinity }}
               className="absolute inset-0 bg-orange-500/30 blur-2xl pointer-events-none"
            />
            {brandIcon || (
              <img 
                src="https://api.a0.dev/assets/image?text=minimalist%20grayscale%20swirl%20geometric%20leaf%20logo%20modern%20clean&aspect=1:1" 
                alt="VEDAQ Swirl Logo"
                className="w-full h-full object-contain brightness-150 relative z-20"
              />
            )}
          </div>
        </div>

        {/* Bottom line decorative */}
        <div className="absolute bottom-32 sm:bottom-34 h-[1px] bg-gradient-to-r from-transparent via-zinc-800 to-transparent w-full left-0 opacity-50"></div>

        {/* Stronger bottom orange shadow/glow for depth */}
        <div className="bg-gradient-to-t from-orange-500/20 via-orange-500/5 to-transparent absolute bottom-0 left-0 w-full h-64 pointer-events-none"></div>
      </footer>
    </section>
  );
};
