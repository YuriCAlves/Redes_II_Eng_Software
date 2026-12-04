// Ícones de traço (SVG inline, sem dependência externa: o console roda sem internet).
const P = {
  overview: "M3 13h6V3H3zM15 21h6V11h-6zM3 21h6v-4H3zM15 7h6V3h-6z",
  services: "M4 6h16M4 12h16M4 18h16M7 6h.01M7 12h.01M7 18h.01",
  files: "M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z",
  mail: "M3 6h18v12H3zM3 7l9 6 9-6",
  ssh: "M4 5h16v14H4zM8 10l3 2-3 2M13 15h3",
  dns: "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM3.6 9h16.8M3.6 15h16.8M12 3c2.5 2.6 3.5 5.6 3.5 9s-1 6.4-3.5 9c-2.5-2.6-3.5-5.6-3.5-9s1-6.4 3.5-9z",
  dhcp: "M5 12h14M12 5v14M5 5h4v4H5zM15 15h4v4h-4zM15 5h4v4h-4zM5 15h4v4H5z",
  lab: "M3 4h18v12H3zM8 20h8M12 16v4",
  radius: "M12 3l8 3v6c0 4.5-3.4 8.3-8 9-4.6-.7-8-4.5-8-9V6zM9 12l2 2 4-4",
  logs: "M6 3h9l4 4v14H6zM14 3v5h5M9 13h7M9 17h5",
  audit: "M12 8v4l3 2M12 3a9 9 0 1 0 9 9",
  logout: "M15 4h4v16h-4M10 8l-4 4 4 4M6 12h10",
};

export function Icon({ name, size = 18 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8"
      strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d={P[name]} />
    </svg>
  );
}

// Marca do console: nó central ligado a quatro serviços (rede em estrela).
export function Logo({ size = 28 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" aria-hidden="true">
      <rect x="1" y="1" width="30" height="30" rx="7" fill="#0b1a24" stroke="#22d3ee" strokeOpacity=".5" />
      <g stroke="#22d3ee" strokeWidth="1.6">
        <path d="M16 16L8 8M16 16l8-8M16 16l-8 8M16 16l8 8" strokeOpacity=".7" />
      </g>
      <circle cx="16" cy="16" r="3.6" fill="#22d3ee" />
      <circle cx="8" cy="8" r="2.2" fill="#34d399" />
      <circle cx="24" cy="8" r="2.2" fill="#34d399" />
      <circle cx="8" cy="24" r="2.2" fill="#34d399" />
      <circle cx="24" cy="24" r="2.2" fill="#fbbf24" />
    </svg>
  );
}
