import { CountUp } from "./CountUp";
import { Reveal } from "./Reveal";

const TONE = {
  cerulean: ["text-cerulean-ink", "border-cerulean"], marigold: ["text-marigold-ink", "border-marigold"],
  leaf: ["text-leaf-ink", "border-leaf"], raspberry: ["text-raspberry-ink", "border-raspberry"],
} as const;

/** Three big numbers on the page separated by coloured rules (no tiles). Only real, meaningful counts belong here. */
export function FluidStats({ label, items }: { label: string; items: { n: number; label: string; tone: keyof typeof TONE }[] }) {
  return (
    <section aria-label={label} className="relative z-10 grid grid-cols-3 px-4 pt-8 sm:px-14 lg:pt-14">
      {items.map((x, i) => (
        <Reveal key={x.label} delay={i * 90} className={i ? `border-s-4 ps-3 sm:ps-7 ${TONE[x.tone][1]}` : ""}>
          <p className={`text-5xl font-extrabold leading-none sm:text-[5rem] ${TONE[x.tone][0]}`}><CountUp to={x.n} /></p>
          <p className="mt-1 text-caption font-bold sm:text-body">{x.label}</p>
        </Reveal>
      ))}
    </section>
  );
}
