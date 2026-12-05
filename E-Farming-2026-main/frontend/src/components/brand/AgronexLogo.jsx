import { cn } from "../../utils/cn";

export function AgronexLogo({
  compact = false,
  dark = false,
  subtitle = "Smart Farm Intelligence",
  className = "",
}) {
  return (
    <div className={cn("inline-flex items-center gap-2.5 select-none", className)}>
      <svg
        xmlns="http://www.w3.org/2000/svg"
        viewBox="0 0 64 64"
        fill="none"
        className="h-9 w-9 shrink-0 rounded-xl shadow-sm"
        aria-hidden="true"
      >
        <defs>
          <linearGradient id="agxEmblem" x1="6" y1="4" x2="58" y2="60" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#103323" />
            <stop offset="100%" stopColor="#1B6D3C" />
          </linearGradient>
          <linearGradient id="agxLeaf" x1="18" y1="14" x2="46" y2="46" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#ECFDF3" />
            <stop offset="100%" stopColor="#5BC284" />
          </linearGradient>
        </defs>
        <rect width="64" height="64" rx="16" fill="url(#agxEmblem)" />
        <path
          d="M14 48C22 44 33 43 50 48"
          stroke="#5BC284"
          strokeOpacity="0.45"
          strokeWidth="2.5"
          strokeLinecap="round"
        />
        <path
          d="M32 13C22.5 20 18 28.5 18.5 37C19 42 24 45.5 31.5 45.5C39 45.5 44.5 41 45.5 34C46.5 26.5 42 18.5 32 13Z"
          fill="url(#agxLeaf)"
        />
        <path
          d="M32 22.5V45.5M32 33.5L25 28M32 38.5L39 32.5"
          stroke="#103323"
          strokeWidth="2.6"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <circle cx="47" cy="17.5" r="4" fill="#E6A954" />
        <circle cx="47" cy="17.5" r="7" stroke="#E6A954" strokeOpacity="0.4" strokeWidth="1.5" />
      </svg>

      {!compact && (
        <div className="leading-tight">
          <span
            className={cn(
              "block font-display text-base font-extrabold tracking-tight",
              dark ? "text-white" : "text-forest-950",
            )}
          >
            AGRONEX
          </span>
          {subtitle && (
            <span
              className={cn(
                "block text-[11px] font-medium",
                dark ? "text-agri-200/80" : "text-agri-700",
              )}
            >
              {subtitle}
            </span>
          )}
        </div>
      )}
    </div>
  );
}
