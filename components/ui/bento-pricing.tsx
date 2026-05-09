
'use client';
import React from 'react';
import { cn } from '../../lib/utils';
import { Button } from './button';
import { Badge } from './badge';
import { CheckIcon, SparklesIcon } from 'lucide-react';
import { motion } from 'framer-motion';

type PricingCardProps = {
	titleBadge: string;
	priceLabel: string;
	priceSuffix?: string;
	features: string[];
	cta?: string;
	className?: string;
};

function FilledCheck() {
	return (
		<div className="bg-orange-600 text-white rounded-full p-0.5">
			<CheckIcon className="size-3" strokeWidth={3} />
		</div>
	);
}

function PricingCard({
	titleBadge,
	priceLabel,
	priceSuffix = '/month',
	features,
	cta = 'Subscribe',
	className,
}: PricingCardProps) {
	return (
		<div
			className={cn(
				'bg-zinc-900/40 border-zinc-800/50 relative overflow-hidden rounded-xl border group border-beam-container',
				'backdrop-blur-md transition-all hover:border-zinc-700/50 hover:bg-zinc-900/60',
				className,
			)}
		>
      <div className="border-beam-animation opacity-0 group-hover:opacity-60 transition-opacity duration-500" />

			<div className="relative z-10 flex items-center gap-3 p-4">
				<Badge variant="secondary" className="uppercase tracking-widest text-[10px]">{titleBadge}</Badge>
				<div className="ml-auto">
					<Button variant="outline" size="sm" className="bg-zinc-900/50 hover:bg-zinc-800">{cta}</Button>
				</div>
			</div>

			<div className="relative z-10 flex items-end gap-2 px-4 py-2">
				<span className="font-mono text-4xl font-semibold tracking-tight text-white">
					{priceLabel}
				</span>
				{priceLabel.toLowerCase() !== 'custom' && priceLabel.toLowerCase() !== '₹0' && (
					<span className="text-zinc-500 text-sm mb-1">{priceSuffix}</span>
				)}
			</div>

			<ul className="relative z-10 text-zinc-400 grid gap-3 p-4 text-xs">
				{features.map((f, i) => (
					<li key={i} className="flex items-center gap-3">
						<FilledCheck />
						<span>{f}</span>
					</li>
				))}
			</ul>
		</div>
	);
}

export function BentoPricing() {
	return (
		<div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-8">
			<div
				className={cn(
					'bg-zinc-900/60 border-orange-500/20 relative w-full overflow-hidden rounded-xl border shadow-[0_0_40px_rgba(249,115,22,0.1)] group border-beam-container',
					'backdrop-blur-lg',
					'lg:col-span-5',
				)}
			>
        <div className="border-beam-animation opacity-60" />

				<div className="pointer-events-none absolute top-0 left-1/2 -mt-2 -ml-20 h-full w-full [mask-image:linear-gradient(white,transparent)]">
					<div className="from-orange-500/10 to-transparent absolute inset-0 bg-gradient-to-r [mask-image:radial-gradient(farthest-side_at_top,white,transparent)]">
						<div
							aria-hidden="true"
							className={cn(
								'absolute inset-0 size-full mix-blend-overlay opacity-20',
								'bg-[linear-gradient(to_right,#f97316_1px,transparent_1px)]',
								'bg-[size:24px]',
							)}
						/>
					</div>
				</div>

				<div className="relative z-10 flex items-center gap-3 p-6">
					<Badge variant="default" className="bg-orange-600 uppercase tracking-widest text-[10px]">PRO SPECIAL</Badge>
					<Badge variant="outline" className="hidden lg:flex uppercase tracking-widest text-[10px] border-orange-500/20 text-orange-400">
						<SparklesIcon className="me-1 size-3" /> Most Recommended
					</Badge>
					<div className="ml-auto">
						<Button className="bg-orange-600 hover:bg-orange-500 text-white shadow-lg shadow-orange-500/40">Upgrade to Pro</Button>
					</div>
				</div>
				<div className="flex flex-col p-6 lg:flex-row relative z-10">
					<div className="pb-4 lg:w-[35%]">
						<span className="font-mono text-5xl font-semibold tracking-tight text-white">
							₹499
						</span>
						<span className="text-zinc-500 text-sm ml-1">/month</span>
					</div>
					<ul className="text-zinc-400 grid grid-cols-1 md:grid-cols-2 gap-x-6 gap-y-3 text-xs lg:w-[65%]">
						{[
							'Real-time market data',
							'Full chart timeframes (1D–ALL)',
							'Advanced indicators (RSI, MACD, VWAP)',
							'Fundamentals + financial statements',
							'Unlimited watchlists',
							'Email alerts & notifications',
						].map((f, i) => (
							<li key={i} className="flex items-center gap-3">
								<FilledCheck />
								<span className="leading-relaxed">{f}</span>
							</li>
						))}
					</ul>
				</div>
			</div>

			<PricingCard
				titleBadge="STARTER"
				priceLabel="₹0"
				cta="Get Started"
				features={[
					'Live price charts (1D–1Y)',
					'Basic indicators (SMA, EMA)',
					'Company overview & ratios',
					'Limited watchlist',
					'Delayed data (5–15 min)',
				]}
				className="lg:col-span-3"
			/>

			<PricingCard
				titleBadge="TEAMS"
				priceLabel="₹1,499"
				cta="Start Team Plan"
				features={[
					'Everything in Pro',
					'Multi-user access (up to 5)',
					'Shared dashboards & watchlists',
					'Strategy backtesting (basic)',
					'API access (limited)',
				]}
				className="lg:col-span-4"
			/>

			<PricingCard
				titleBadge="ENTERPRISE"
				priceLabel="Custom"
				cta="Contact Sales"
				features={[
					'Everything in Teams',
					'Real-time streaming (WebSocket)',
					'Unlimited API access',
					'Dedicated account manager',
					'SLA & on-prem deployment',
				]}
				className="lg:col-span-4"
			/>
		</div>
	);
}
