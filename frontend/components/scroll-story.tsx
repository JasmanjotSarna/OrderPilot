"use client";
import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import {
  ArrowRight,
  BookOpen,
  Check,
  FileSpreadsheet,
  FileText,
  Image as ImageIcon,
  MessageSquare,
  RotateCcw,
  ShieldCheck,
} from "lucide-react";

const SCENES = [
  {
    id: "chaos",
    eyebrow: "SCENE 01 · THE CHAOS",
    title: "Orders arrive everywhere, in every format",
    copy: "WhatsApp Hinglish texts, handwritten slips, blurry photos, PDF purchase orders, Excel sheets, and last-minute quantity corrections.",
  },
  {
    id: "organise",
    eyebrow: "SCENE 02 · ORGANISATION",
    title: "OrderPilot structures every line and flags gaps",
    copy: "Quantities, units, electrical specs (1.5 sqmm, 32A DP), and customer nicknames are matched against your catalogue—never guessed.",
  },
  {
    id: "verify",
    eyebrow: "SCENE 03 · HUMAN VERIFICATION",
    title: "Side-by-side review in seconds",
    copy: "Your team sees the original message next to every structured line and resolves ambiguities with one click before approval.",
  },
  {
    id: "output",
    eyebrow: "SCENE 04 · BUSINESS OUTPUT",
    title: "Ready for dispatch, quotation, and accounting",
    copy: "Generate verified sales orders, customer quotations, branded product booklets, and Tally-compatible Excel exports.",
  },
];

export function ScrollStory() {
  const [active, setActive] = useState(0);
  const [resolvedBrand, setResolvedBrand] = useState(false);
  const [skipped, setSkipped] = useState(false);
  const refs = useRef<(HTMLDivElement | null)[]>([]);

  useEffect(() => {
    if (skipped) return;
    const observer = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (entry.isIntersecting) {
            const idx = Number((entry.target as HTMLElement).dataset.sceneIdx);
            if (!Number.isNaN(idx)) setActive(idx);
          }
        }
      },
      { rootMargin: "-35% 0px -45% 0px", threshold: 0.1 },
    );
    refs.current.forEach((el) => el && observer.observe(el));
    return () => observer.disconnect();
  }, [skipped]);

  return (
    <section
      id="story"
      className="max-w-6xl mx-auto px-4 sm:px-6 py-16 sm:py-24"
      aria-label="How OrderPilot transforms wholesale orders"
    >
      <div className="flex flex-wrap items-end justify-between gap-4 mb-10">
        <div>
          <div className="text-xs font-semibold tracking-wider uppercase text-blue-600 mb-2">
            From chaos to clarity
          </div>
          <h2 className="text-2xl sm:text-3xl font-bold tracking-tight text-slate-950">
            Watch an unstructured order become dispatch-ready
          </h2>
        </div>
        <div className="flex items-center gap-2 text-xs">
          <button
            type="button"
            onClick={() => {
              setSkipped(false);
              setActive(0);
              setResolvedBrand(false);
              refs.current[0]?.scrollIntoView({ behavior: "smooth", block: "center" });
            }}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-200 bg-white text-slate-700 hover:border-slate-300"
          >
            <RotateCcw size={13} /> Replay
          </button>
          <button
            type="button"
            onClick={() => {
              setSkipped(true);
              setActive(3);
              setResolvedBrand(true);
            }}
            className="px-3 py-1.5 rounded-lg border border-slate-200 bg-white text-slate-600 hover:text-slate-900"
          >
            Skip to output
          </button>
        </div>
      </div>

      <div className="grid lg:grid-cols-12 gap-8 items-start">
        {/* Left narrative steps */}
        <div className="lg:col-span-5 grid gap-4">
          {SCENES.map((s, i) => {
            const isCurrent = active === i;
            return (
              <div
                key={s.id}
                ref={(el) => {
                  refs.current[i] = el;
                }}
                data-scene-idx={i}
                onClick={() => setActive(i)}
                className={`cursor-pointer rounded-xl border p-5 transition-all duration-200 ${
                  isCurrent
                    ? "bg-white border-blue-600 shadow-sm"
                    : "bg-slate-50/70 border-slate-200/80 opacity-75 hover:opacity-100"
                }`}
              >
                <div className="text-[11px] font-semibold tracking-wider text-blue-600">
                  {s.eyebrow}
                </div>
                <h3 className="text-base font-semibold text-slate-950 mt-1">
                  {s.title}
                </h3>
                <p className="text-sm text-slate-600 mt-1.5 leading-relaxed">
                  {s.copy}
                </p>
              </div>
            );
          })}
        </div>

        {/* Right sticky visual stage */}
        <div className="lg:col-span-7 lg:sticky lg:top-24">
          <div className="bg-slate-950 text-white rounded-2xl border border-slate-800 p-5 sm:p-6 shadow-lg min-h-[380px] flex flex-col justify-between transition-all duration-200">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3 text-xs text-slate-400">
              <span>{SCENES[active].eyebrow}</span>
              <span className="text-slate-400">Illustrative preview</span>
            </div>

            {/* Scene 0: Chaos */}
            {active === 0 && (
              <div className="grid sm:grid-cols-2 gap-3 my-5 op-fade-up">
                <div className="rounded-xl bg-slate-900 border border-slate-800 p-3.5 text-xs">
                  <div className="flex items-center gap-1.5 text-emerald-400 font-medium mb-1.5">
                    <MessageSquare size={14} /> WhatsApp · Sharma Traders
                  </div>
                  <p className="text-slate-200 leading-relaxed">
                    &ldquo;Bhai Havells 1.5 red wire 10 coil, Polycab 2.5 black 5 bundle, Anchor Roma 6A 4 dabbe, 32A DP MCB 10 pcs.&rdquo;
                  </p>
                </div>
                <div className="rounded-xl bg-slate-900 border border-slate-800 p-3.5 text-xs">
                  <div className="flex items-center gap-1.5 text-amber-400 font-medium mb-1.5">
                    <ImageIcon size={14} /> Handwritten Slip Photo
                  </div>
                  <p className="text-slate-300 leading-relaxed">
                    &ldquo;10 nahi 15 pcs MCB karna · rate purana lagana&rdquo;
                  </p>
                </div>
                <div className="rounded-xl bg-slate-900 border border-slate-800 p-3.5 text-xs flex items-center justify-between">
                  <span className="flex items-center gap-2 text-slate-200">
                    <FileText size={14} className="text-blue-400" /> PO-4421.pdf
                  </span>
                  <span className="text-slate-400">Scanned 2 pages</span>
                </div>
                <div className="rounded-xl bg-slate-900 border border-slate-800 p-3.5 text-xs flex items-center justify-between">
                  <span className="flex items-center gap-2 text-slate-200">
                    <FileSpreadsheet size={14} className="text-emerald-400" /> Requirement.xlsx
                  </span>
                  <span className="text-slate-400">18 rows</span>
                </div>
              </div>
            )}

            {/* Scene 1: Organisation */}
            {active === 1 && (
              <div className="my-5 grid gap-2.5 op-fade-up">
                {[
                  { name: "Havells 1.5 sqmm Red Wire 90m", qty: "10 coil", badge: "Matched", ok: true },
                  { name: "Polycab 2.5 sqmm Black Wire 90m", qty: "5 bundle", badge: "Matched", ok: true },
                  { name: "Anchor Roma 6A 1-Way Switch", qty: "4 dabbe", badge: "Matched", ok: true },
                  { name: "32A Double Pole MCB", qty: "15 pcs (corrected)", badge: "Choose brand", ok: false },
                ].map((row) => (
                  <div
                    key={row.name}
                    className="flex items-center justify-between rounded-lg bg-slate-900 border border-slate-800 px-3.5 py-2.5 text-xs"
                  >
                    <div>
                      <div className="font-medium text-white">{row.name}</div>
                      <div className="text-slate-400 mt-0.5 tabular-nums">Qty: {row.qty}</div>
                    </div>
                    <span
                      className={`px-2 py-0.5 rounded font-medium ${
                        row.ok
                          ? "bg-emerald-500/15 text-emerald-300 border border-emerald-500/30"
                          : "bg-amber-500/15 text-amber-300 border border-amber-500/30"
                      }`}
                    >
                      {row.badge}
                    </span>
                  </div>
                ))}
              </div>
            )}

            {/* Scene 2: Human Verification */}
            {active === 2 && (
              <div className="my-5 grid sm:grid-cols-2 gap-4 op-fade-up">
                <div className="rounded-xl bg-slate-900 border border-slate-800 p-4 text-xs">
                  <div className="text-slate-400 font-semibold mb-2">ORIGINAL SOURCE</div>
                  <p className="text-slate-200 leading-relaxed">
                    &ldquo;...<mark className="bg-amber-400/20 text-amber-200 px-1 rounded">32A DP MCB 10 pcs</mark> bhej dena, sorry <mark className="bg-blue-400/20 text-blue-200 px-1 rounded">10 nahi 15 pcs</mark>.&rdquo;
                  </p>
                </div>
                <div className="rounded-xl bg-slate-900 border border-slate-800 p-4 text-xs grid gap-3">
                  <div className="text-slate-400 font-semibold">RESOLVE AMBIGUITY</div>
                  <div className="text-white font-medium">32A Double Pole MCB · Qty 15 pcs</div>
                  {!resolvedBrand ? (
                    <div className="flex flex-wrap gap-2">
                      <button
                        type="button"
                        onClick={() => setResolvedBrand(true)}
                        className="px-2.5 py-1.5 rounded-md bg-blue-600 hover:bg-blue-500 text-white font-medium"
                      >
                        Select Schneider 32A DP
                      </button>
                      <button
                        type="button"
                        onClick={() => setResolvedBrand(true)}
                        className="px-2.5 py-1.5 rounded-md bg-slate-800 hover:bg-slate-700 text-slate-200"
                      >
                        Havells 32A DP
                      </button>
                    </div>
                  ) : (
                    <div className="inline-flex items-center gap-1.5 text-emerald-400 font-medium">
                      <Check size={14} /> Confirmed: Schneider 32A DP MCB 10kA
                    </div>
                  )}
                </div>
              </div>
            )}

            {/* Scene 3: Business Output */}
            {active === 3 && (
              <div className="my-5 grid sm:grid-cols-2 gap-3 op-fade-up">
                <div className="rounded-xl bg-slate-900 border border-slate-800 p-4 text-xs">
                  <div className="flex items-center gap-1.5 text-emerald-400 font-semibold mb-1">
                    <ShieldCheck size={14} /> Approved Sales Order
                  </div>
                  <div className="text-white font-semibold">OP-0042 · Sharma Traders</div>
                  <div className="text-slate-400 mt-1">4 verified lines · Snapshot locked</div>
                </div>
                <div className="rounded-xl bg-slate-900 border border-slate-800 p-4 text-xs">
                  <div className="flex items-center gap-1.5 text-blue-400 font-semibold mb-1">
                    <FileText size={14} /> Quotation PDF
                  </div>
                  <div className="text-white font-semibold">QT-0018 · Executive Template</div>
                  <div className="text-slate-400 mt-1">GST &amp; terms included · Private margin hidden</div>
                </div>
                <div className="rounded-xl bg-slate-900 border border-slate-800 p-4 text-xs">
                  <div className="flex items-center gap-1.5 text-indigo-300 font-semibold mb-1">
                    <BookOpen size={14} /> Branded Booklet
                  </div>
                  <div className="text-white font-semibold">2026 Electrical Price List</div>
                  <div className="text-slate-400 mt-1">Customer-ready PDF catalogue</div>
                </div>
                <div className="rounded-xl bg-slate-900 border border-slate-800 p-4 text-xs">
                  <div className="flex items-center gap-1.5 text-emerald-300 font-semibold mb-1">
                    <FileSpreadsheet size={14} /> Excel &amp; Tally Export
                  </div>
                  <div className="text-white font-semibold">TallyPrime Voucher Ready</div>
                  <div className="text-slate-400 mt-1">Verified totals · Zero invented quantities</div>
                </div>
              </div>
            )}

            <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-800 pt-3 text-xs">
              <div className="flex gap-1.5">
                {SCENES.map((s, idx) => (
                  <button
                    key={s.id}
                    type="button"
                    aria-label={`Jump to ${s.eyebrow}`}
                    onClick={() => setActive(idx)}
                    className={`h-1.5 rounded-full transition-all ${
                      active === idx ? "w-6 bg-blue-500" : "w-2 bg-slate-700 hover:bg-slate-600"
                    }`}
                  />
                ))}
              </div>
              <Link
                href="/demo"
                className="inline-flex items-center gap-1.5 text-blue-400 hover:text-blue-300 font-medium"
              >
                Try interactive sandbox <ArrowRight size={13} />
              </Link>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
