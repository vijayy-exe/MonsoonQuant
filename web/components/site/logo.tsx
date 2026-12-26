/** Rain falling in the shape of an M, with the settlement as the last drop. */
export function LogoMark({ size = 28 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" aria-hidden="true">
      <g fill="var(--logo-rain, currentColor)">
        <rect x="5" y="8" width="8" height="48" rx="4" />
        <rect x="16.5" y="15" width="8" height="22" rx="4" />
        <rect x="39.5" y="15" width="8" height="22" rx="4" />
        <rect x="51" y="8" width="8" height="48" rx="4" />
      </g>
      <rect x="28" y="28" width="8" height="22" rx="4" fill="var(--real)" />
    </svg>
  );
}
