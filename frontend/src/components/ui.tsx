import { motion, type MotionStyle } from "framer-motion";
import type { ReactNode } from "react";
import { soft } from "../lib/i18n";

export function Card({ children, className = "", style }: { children: ReactNode; className?: string; style?: MotionStyle }) {
  return (
    <motion.article
      layout="position"
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.35, ease: [0.2, 0.8, 0.2, 1] }}
      className={`card ${className}`}
      style={style}
    >
      {children}
    </motion.article>
  );
}

export function Pill({ color, children }: { color: string; children: ReactNode }) {
  return (
    <span className="inline-flex items-center whitespace-nowrap rounded-[10px] px-3 py-1 text-[14px] font-medium text-ink"
      style={{ background: soft(color, 0.22) }}>
      {children}
    </span>
  );
}

export function Bar({ value, color, className = "h-1.5" }: { value: number; color: string; className?: string }) {
  return (
    <div className={`overflow-hidden rounded-full bg-[#EEEEF3] ${className}`}>
      <motion.div className="h-full rounded-full" style={{ background: color }}
        initial={false} animate={{ width: `${Math.max(0, Math.min(1, value)) * 100}%` }}
        transition={{ duration: 0.5, ease: [0.2, 0.8, 0.2, 1] }} />
    </div>
  );
}

export function Segmented<V extends string>({ options, value, onChange, label }:
  { options: { value: V; label: ReactNode }[]; value: V; onChange: (v: V) => void; label: string }) {
  return (
    <div role="tablist" aria-label={label} className="scroll-none flex gap-1 overflow-x-auto rounded-[14px] bg-[#F2F2F5] p-1">
      {options.map((o) => (
        <button key={o.value} role="tab" aria-selected={o.value === value} onClick={() => onChange(o.value)}
          className={`relative whitespace-nowrap rounded-[10px] px-4 py-2 text-[14px] transition-colors ${o.value === value ? "text-ink" : "text-muted hover:text-ink"}`}>
          {o.value === value && (
            <motion.span layoutId={`seg-${label}`} className="absolute inset-0 rounded-[10px] bg-white shadow-[0_2px_8px_-4px_rgba(21,23,28,.25)]"
              transition={{ type: "spring", stiffness: 500, damping: 40 }} />
          )}
          <span className="relative">{o.label}</span>
        </button>
      ))}
    </div>
  );
}

/** Semicircle gauge, 0..1. */
export function Gauge({ value }: { value: number }) {
  const len = Math.PI * 80;
  return (
    <svg viewBox="0 0 200 116" className="w-full">
      <defs>
        <linearGradient id="gauge" x1="0" x2="1">
          <stop offset="0" stopColor="#F8DA9A" />
          <stop offset="1" stopColor="#F1AC3B" />
        </linearGradient>
      </defs>
      <path d="M20 104 A80 80 0 0 1 180 104" fill="none" stroke="#F2F2F5" strokeWidth="14" strokeLinecap="round" />
      <motion.path d="M20 104 A80 80 0 0 1 180 104" fill="none" stroke="url(#gauge)" strokeWidth="14" strokeLinecap="round"
        strokeDasharray={`${len} ${len}`} initial={false} animate={{ strokeDashoffset: len * (1 - value) }}
        transition={{ duration: 0.7, ease: [0.2, 0.8, 0.2, 1] }} />
      <text x="100" y="98" textAnchor="middle" fontSize="38" fontWeight="500" fill="#15171C" letterSpacing="-1.5">
        {Math.round(value * 100)}%
      </text>
    </svg>
  );
}
