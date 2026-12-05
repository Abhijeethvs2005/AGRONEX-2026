import { animate, motion, useReducedMotion } from "framer-motion";
import { useEffect, useRef, useState } from "react";
import { cn } from "../../utils/cn";

export function MotionPage({ children, className = "" }) {
  const prefersReduced = useReducedMotion();
  if (prefersReduced) {
    return <div className={className}>{children}</div>;
  }
  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.28, ease: [0.22, 1, 0.36, 1] }}
      className={className}
    >
      {children}
    </motion.div>
  );
}

export function TiltCard({ children, className = "", subtle = false }) {
  const prefersReduced = useReducedMotion();
  const cardRef = useRef(null);
  const [tilt, setTilt] = useState({ rx: 0, ry: 0, hover: false });

  const handleMove = (e) => {
    if (prefersReduced) return;
    if (typeof window !== "undefined" && window.matchMedia("(pointer: coarse)").matches) return;
    const el = cardRef.current;
    if (!el) return;
    const rect = el.getBoundingClientRect();
    const x = (e.clientX - rect.left) / rect.width - 0.5;
    const y = (e.clientY - rect.top) / rect.height - 0.5;
    const maxDeg = subtle ? 3 : 5;
    setTilt({
      rx: Number((-y * maxDeg).toFixed(2)),
      ry: Number((x * maxDeg).toFixed(2)),
      hover: true,
    });
  };

  const handleLeave = () => {
    setTilt({ rx: 0, ry: 0, hover: false });
  };

  return (
    <div className="perspective-1000">
      <div
        ref={cardRef}
        onMouseMove={handleMove}
        onMouseLeave={handleLeave}
        style={
          prefersReduced
            ? undefined
            : {
                transform: `rotateX(${tilt.rx}deg) rotateY(${tilt.ry}deg) translateZ(${tilt.hover ? "4px" : "0px"})`,
                transition: tilt.hover
                  ? "transform 120ms ease-out, box-shadow 200ms ease"
                  : "transform 300ms cubic-bezier(0.22, 1, 0.36, 1), box-shadow 250ms ease",
              }
        }
        className={cn(
          "rounded-2xl border border-border-subtle bg-white shadow-[var(--shadow-card)] hover:shadow-[var(--shadow-card-hover)]",
          className,
        )}
      >
        {children}
      </div>
    </div>
  );
}

export function RevealSection({ children, className = "", delay = 0 }) {
  const prefersReduced = useReducedMotion();
  if (prefersReduced) {
    return <div className={className}>{children}</div>;
  }
  return (
    <motion.div
      initial={{ opacity: 0, y: 14 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, margin: "-40px" }}
      transition={{ duration: 0.35, delay, ease: [0.22, 1, 0.36, 1] }}
      className={className}
    >
      {children}
    </motion.div>
  );
}

export function AnimatedNumber({ value, formatter }) {
  const prefersReduced = useReducedMotion();
  const num = Number(value || 0);
  const [display, setDisplay] = useState(prefersReduced ? num : 0);

  useEffect(() => {
    if (prefersReduced || Number.isNaN(num)) {
      setDisplay(num);
      return undefined;
    }
    const ctrl = animate(0, num, {
      duration: 0.65,
      ease: [0.22, 1, 0.36, 1],
      onUpdate: (latest) => setDisplay(latest),
    });
    return () => ctrl.stop();
  }, [num, prefersReduced]);

  if (formatter) return <span className="tabular-nums">{formatter(display)}</span>;
  return <span className="tabular-nums">{Math.round(display)}</span>;
}

export function AgriLoader({ label = "Loading farm telemetry..." }) {
  return (
    <div className="flex flex-col items-center justify-center gap-3 py-14 text-center">
      <div className="relative flex h-12 w-12 items-center justify-center">
        <span className="absolute inset-0 animate-ping rounded-full bg-agri-400/30" />
        <span className="relative flex h-10 w-10 items-center justify-center rounded-2xl bg-forest-900 text-agri-300 shadow">
          <svg viewBox="0 0 24 24" className="h-5 w-5 animate-pulse" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M12 20V10M12 10C12 6.5 15 4 19 4c0 4-2.5 7-7 6M12 14c-4.5 1-7-2-7-6 4 0 7 2.5 7 6z" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
        </span>
      </div>
      <p className="text-xs font-medium text-slate-600">{label}</p>
    </div>
  );
}
