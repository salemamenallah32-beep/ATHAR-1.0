import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import group from "../assets/illustrations/group.webp";
import { Blob } from "./Blobs";
import { Reveal } from "./Reveal";

/** v2 fluid hero: big type on soft shapes, the team illustration standing on the page. Shared by the portals. */
export function FluidHero({ eyebrow, prefix, name, text, cta }: { eyebrow: string; prefix: string; name: string; text: string; cta?: { to: string; label: string } }) {
  return (
    <section className="relative px-4 pb-16 pt-10 sm:px-14 lg:min-h-[500px] lg:pb-32">
      <div aria-hidden="true" className="absolute inset-0 overflow-hidden">
        <Blob shape="a" fill="#E3F4FA" size={640} className="-start-40 -top-28 animate-morph" />
        <Blob shape="b" fill="#FDF5E5" size={620} className="-end-32 top-4 animate-morph-rev" />
        <Blob shape="c" fill="#EDF5E9" size={520} className="end-1/4 -bottom-64 animate-morph" />
      </div>
      <div className="relative z-10 max-w-xl lg:max-w-[46%]">
        <Reveal><p className="text-label font-extrabold uppercase tracking-[0.14em] text-cerulean-ink rtl:tracking-normal">{eyebrow}</p></Reveal>
        <Reveal delay={80}><h1 className={`disp mt-3 ${name.length > 16 ? "text-[2.25rem] sm:text-[3.25rem]" : "text-[2.5rem] sm:text-[4rem]"}`}>{prefix} <em className="not-italic text-cerulean-ink"><bdi>{name}</bdi></em></h1></Reveal>
        <Reveal delay={160}><p className="mt-4 max-w-lg text-xl text-navy/85">{text}</p></Reveal>
        {cta && <Reveal delay={240} className="mt-7"><Link to={cta.to} className="inline-flex min-h-[54px] items-center rounded-full bg-leaf px-8 font-extrabold text-navy shadow-[0_5px_0_var(--color-leaf-ink)] transition hover:-translate-y-1 active:translate-y-0.5 active:shadow-none">{cta.label}</Link></Reveal>}
      </div>
      <img src={group} alt="" aria-hidden="true" width={1430} height={925}
        className="pointer-events-none relative z-0 mx-auto mt-8 w-full max-w-xl animate-bob lg:absolute lg:bottom-[-20px] lg:end-[3%] lg:mt-0 lg:w-[46%] lg:max-w-[720px]" />
    </section>
  );
}

export const highlight = "bg-[linear-gradient(transparent_55%,var(--color-marigold)_55%)] px-1";

export function SectionTitle({ id, children, mark = true, className = "text-3xl sm:text-4xl" }: { id?: string; children: ReactNode; mark?: boolean; className?: string }) {
  return <h2 id={id} className={`disp ${className}`}>{mark ? <span className={highlight}>{children}</span> : children}</h2>;
}
