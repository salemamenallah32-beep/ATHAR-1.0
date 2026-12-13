/** Soft decorative colour shapes (logo-colour tints). Purely decorative. */
const P = {
  a: "M43 -62c15 8 25 25 31 44s6 41-6 55-34 20-54 20-37-8-48-23-13-37-3-55 33-30 52-34 14-14 28-7z",
  b: "M47 -66c13 10 20 28 22 45s-1 33-12 46-28 22-46 24-37-6-49-21-16-38-9-56 24-32 44-38 34-10 50 0z",
  c: "M40 -57c14 9 27 23 31 40s-1 36-13 49-31 21-50 20-37-11-47-28-11-38-1-53 32-25 51-29 15-8 29 1z",
};
export function Blob({ shape = "a", fill, size = 600, className = "" }: { shape?: keyof typeof P; fill: string; size?: number; className?: string }) {
  return (
    <svg aria-hidden="true" width={size} height={size} viewBox="0 0 200 200" className={`pointer-events-none absolute ${className}`}>
      <path fill={fill} d={P[shape]} transform="translate(100 100)" />
    </svg>
  );
}
