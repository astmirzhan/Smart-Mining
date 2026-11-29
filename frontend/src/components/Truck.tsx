import { AnimatePresence, motion } from "framer-motion";
import { useState } from "react";

/**
 * Haul truck hero image. public/truck.png is a photo-style render on a white
 * background; multiply blending lets the white melt into the page background.
 * Falls back to a drawn truck when the image is missing.
 */
export function Truck({ size = "hero", tint, k }: { size?: "hero" | "mini"; tint?: string; k?: string }) {
  const [failed, setFailed] = useState(false);
  const cls = size === "hero" ? "w-[118%] max-w-[860px] -mr-[16%]" : "w-[132px]";
  return (
    <AnimatePresence mode="popLayout" initial={false}>
      <motion.div key={k ?? "truck"} className={`relative ${cls}`}
        initial={{ opacity: 0, x: size === "hero" ? 24 : 0 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -24 }}
        transition={{ duration: 0.45, ease: [0.2, 0.8, 0.2, 1] }}>
        {!failed ? (
          <img src="/truck.png" alt="" draggable={false} onError={() => setFailed(true)}
            className="block w-full select-none mix-blend-multiply" />
        ) : (
          <TruckArt />
        )}
        {tint && size === "hero" && (
          <span className="pointer-events-none absolute left-[46%] top-[14%] h-[10%] w-[40%] rounded-full opacity-60 blur-2xl"
            style={{ background: tint }} />
        )}
      </motion.div>
    </AnimatePresence>
  );
}

function TruckArt() {
  return (
    <svg viewBox="0 0 760 420" className="block w-full">
      <defs>
        <linearGradient id="tb" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#fff" /><stop offset="1" stopColor="#DFE2E8" /></linearGradient>
      </defs>
      <path d="M250 96 L700 70 Q712 70 710 84 L690 246 L300 246 L272 122 L250 116 Z" fill="url(#tb)" stroke="#D3D7DE" />
      <rect x="120" y="248" width="540" height="34" rx="9" fill="#C8CCD4" />
      <rect x="92" y="190" width="176" height="66" rx="12" fill="url(#tb)" stroke="#D3D7DE" />
      <rect x="120" y="118" width="120" height="92" rx="12" fill="url(#tb)" stroke="#D3D7DE" />
      <rect x="136" y="130" width="74" height="50" rx="7" fill="#3A404C" />
      {[192, 560].map((cx) => (
        <g key={cx}><circle cx={cx} cy="322" r="70" fill="#25282F" /><circle cx={cx} cy="322" r="40" fill="#DADDE3" /><circle cx={cx} cy="322" r="12" fill="#9096A1" /></g>
      ))}
    </svg>
  );
}
