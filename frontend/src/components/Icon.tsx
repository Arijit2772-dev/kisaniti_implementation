import type { ReactNode } from "react";

/** KisanNiti's own line icons (24 × 24, 2 px stroke, square ends), drawn for this site so no icon package is needed.
 * Every icon is decorative (aria-hidden): the word next to it carries the meaning. */
const PATHS: Record<string, ReactNode> = {
  home: <path d="M3 11 12 3l9 8M5 10v11h5v-6h4v6h5V10" />,
  farmers: (
    <>
      <circle cx="9" cy="7" r="4" />
      <path d="M2 21v-2a6 6 0 0 1 6-6h2a6 6 0 0 1 6 6v2M16 3.5a4 4 0 0 1 0 7M18 13a6 6 0 0 1 4 6v2" />
    </>
  ),
  phone: <path d="M5 3h4l2 5-2.5 1.5a11 11 0 0 0 6 6L16 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 5a2 2 0 0 1 2-2Z" />,
  sack: <path d="M8 3h8l-2 4h-4L8 3ZM10 7c-4 3-6 7-6 10a4 4 0 0 0 4 4h8a4 4 0 0 0 4-4c0-3-2-7-6-10M9 14h6" />,
  rupee: <path d="M6 4h12M6 9h12M9 4c6 0 6 10 0 10H6l8 7" />,
  plan: (
    <>
      <path d="M9 3h6v3H9zM9 4.5H5V21h14V4.5h-4" />
      <path d="m8 13 2.5 2.5L16 10" />
    </>
  ),
  sale: <path d="M5 3h14v18l-3-2-2 2-2-2-2 2-2-2-3 2V3ZM9 8h6M9 12h6M9 16h3" />,
  sensor: <path d="M10 4a2 2 0 1 1 4 0v10.5a4 4 0 1 1-4 0V4ZM12 17v-6" />,
  users: (
    <>
      <circle cx="12" cy="8" r="4" />
      <path d="M4 21v-1a7 7 0 0 1 14 0v1M19 3l2 2-2 2M21 5h-4" />
    </>
  ),
  logout: <path d="M10 3H4v18h6M15 7l5 5-5 5M20 12H9" />,
  globe: (
    <>
      <circle cx="12" cy="12" r="9" />
      <path d="M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18" />
    </>
  ),
  arrow: <path d="M4 12h16M14 6l6 6-6 6" />,
  back: <path d="M20 12H4M10 6l-6 6 6 6" />,
  check: <path d="m4 12 5 5L20 6" />,
  x: <path d="M5 5l14 14M19 5 5 19" />,
  warn: <path d="M12 3 2 21h20L12 3ZM12 10v5M12 18v.5" />,
  info: (
    <>
      <circle cx="12" cy="12" r="9" />
      <path d="M12 11v6M12 7.5v.5" />
    </>
  ),
  pin: (
    <>
      <path d="M12 21s-7-6.5-7-12a7 7 0 0 1 14 0c0 5.5-7 12-7 12Z" />
      <circle cx="12" cy="9" r="2.5" />
    </>
  ),
  truck: (
    <>
      <path d="M2 5h12v11H2zM14 9h4l4 4v3h-8" />
      <circle cx="6" cy="18" r="2" />
      <circle cx="18" cy="18" r="2" />
    </>
  ),
  trend: <path d="M3 17 9 11l4 4 8-8M15 7h6v6" />,
  clock: (
    <>
      <circle cx="12" cy="12" r="9" />
      <path d="M12 7v5l3 3" />
    </>
  ),
  lock: (
    <>
      <path d="M5 11h14v10H5z" />
      <path d="M8 11V7a4 4 0 0 1 8 0v4" />
    </>
  ),
  store: <path d="M3 9h18l-2-5H5L3 9ZM5 9v12h14V9M10 21v-6h4v6" />,
  message: <path d="M4 4h16v12H8l-4 4V4ZM8 9h8M8 12h5" />,
  scale: <path d="M12 3v18M5 21h14M4 8h16M7 8l-3 7a3 3 0 0 0 6 0L7 8ZM17 8l-3 7a3 3 0 0 0 6 0l-3-7" />,
  chart: <path d="M3 3v18h18M7 16v-4M12 16V8M17 16v-7" />,
  hold: <path d="M5 4h14v4H5zM6 8v12h12V8M10 12h4" />,
  plus: <path d="M12 5v14M5 12h14" />,
};

export type IconName = keyof typeof PATHS | "whatsapp";

export function Icon({ name, size = 20, className }: { name: IconName; size?: number; className?: string }) {
  if (name === "whatsapp") return <WhatsAppIcon size={size} className={className} />;
  return (
    <svg
      className={`icon ${className ?? ""}`}
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={2}
      strokeLinecap="square"
      strokeLinejoin="miter"
      aria-hidden="true"
      focusable="false"
    >
      {PATHS[name]}
    </svg>
  );
}

/** A chat bubble with a phone handset in WhatsApp green, so the manager knows the button opens WhatsApp. */
function WhatsAppIcon({ size, className }: { size: number; className?: string }) {
  return (
    <svg className={`icon ${className ?? ""}`} width={size} height={size} viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      <path d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2Z" fill="#25D366" />
      <path
        d="M8.6 6.8c.3-.3.8-.3 1 0l1.2 1.8c.2.3.1.7-.1 1l-.6.6c.6 1.3 1.6 2.3 2.9 2.9l.6-.6c.3-.3.7-.3 1-.1l1.8 1.2c.4.2.4.7.1 1l-.9.9c-.6.6-1.5.8-2.3.4a11 11 0 0 1-5.7-5.7c-.4-.8-.2-1.7.4-2.3l.6-.9Z"
        fill="#fff"
      />
    </svg>
  );
}
