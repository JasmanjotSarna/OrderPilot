"use client";
import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import {
  ArrowRight,
  Check,
  FileSpreadsheet,
  MessageSquare,
  RotateCcw,
} from "lucide-react";
import { OrderPilotMark } from "./brand";

const CHAPTERS = [
  {
    id: "arrive",
    num: "01",
    label: "Orders arrive",
    title: "A customer sends a WhatsApp message",
    copy: "Informal Hinglish shorthand, multiple units, and zero formatting—arriving right in the middle of dispatch.",
    glow: "rgba(49, 94, 251, 0.24)",
  },
  {
    id: "change",
    num: "02",
    label: "Last-minute change",
    title: "A correction arrives mid-conversation",
    copy: "Customers frequently revise quantities minutes later. Missing a follow-up message means a wrong dispatch.",
    glow: "rgba(181, 106, 18, 0.26)",
  },
  {
    id: "organise",
    num: "03",
    label: "Organisation",
    title: "Information separates into structured columns",
    copy: "Product names, specifications, quantities, and units align cleanly into a single readable order sheet.",
    glow: "rgba(49, 94, 251, 0.22)",
  },
  {
    id: "review",
    num: "04",
    label: "Human review",
    title: "You confirm the final quantity",
    copy: "The original message sits beside the proposed order. Confirm whether the switch quantity should be 50 box or 15 box.",
    glow: "rgba(181, 106, 18, 0.28)",
  },
  {
    id: "approval",
    num: "05",
    label: "Approval",
    title: "Verified and locked by your team",
    copy: "Once confirmed, the approved order snapshot is locked—no silent edits, no invented quantities.",
    glow: "rgba(22, 129, 92, 0.28)",
  },
  {
    id: "export",
    num: "06",
    label: "Export",
    title: "Ready for Excel and accounting",
    copy: "Every verified line transforms into a structured spreadsheet ready for billing and dispatch.",
    glow: "rgba(22, 129, 92, 0.24)",
  },
  {
    id: "result",
    num: "07",
    label: "The result",
    title: "Your next order could be this simple.",
    copy: "Every Order Matters. Try the interactive sandbox or explore the workspace with sample data.",
    glow: "rgba(49, 94, 251, 0.26)",
  },
];

export function ScrollStory({initialBoxes}: {initialBoxes?: number | null}) {
  const containerRef = useRef<HTMLDivElement>(null);
  const [position, setChapter] = useState(0);
  const [progress, setProgress] = useState(0);
  const [confirmedQty, setConfirmedQty] = useState<50 | 15>(initialBoxes === 15 ? 15 : 50);
  const [userConfirmed, setUserConfirmed] = useState(!!initialBoxes);
  const [approved, setApproved] = useState(false);
  const [skipped, setSkipped] = useState(false);

  useEffect(() => {
    if (skipped) return;
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    let raf = 0;

    const update = () => {
      const el = containerRef.current;
      if (!el) return;
      const rect = el.getBoundingClientRect();
      const total = Math.max(el.offsetHeight - window.innerHeight, 1);
      const scrolled = Math.min(Math.max(-rect.top, 0), total);
      const p = scrolled / total;
      setProgress(reduced ? 0 : p);
      const idx = Math.min(6, Math.floor(p * 6.99));
      setChapter(idx);
    };

    const onScroll = () => {
      cancelAnimationFrame(raf);
      raf = requestAnimationFrame(update);
    };

    update();
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll);
    return () => {
      cancelAnimationFrame(raf);
      window.removeEventListener("scroll", onScroll);
      window.removeEventListener("resize", onScroll);
    };
  }, [skipped]);

  const chapter = skipped ? 6 : Math.min(position, !userConfirmed ? 3 : !approved ? 4 : 6);
  const current = CHAPTERS[chapter];
  // Continuous 3D perspective tilt that flattens as the order becomes structured
  const tiltX = skipped ? 0 : Math.max(0, 7 - progress * 10);
  const tiltY = skipped ? 0 : Math.sin(progress * Math.PI * 2) * 3.5;

  function jumpTo(idx: number) {
    setSkipped(false);
    setChapter(idx);
    const el = containerRef.current;
    if (!el) return;
    const top = el.offsetTop + (idx / 6.5) * Math.max(el.offsetHeight - window.innerHeight, 0);
    window.scrollTo({ top, behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "instant" : "smooth" });
  }

  return (
    <section
      id="story"
      ref={containerRef}
      aria-label="The journey of an order"
      className="relative bg-[#080B12] text-white border-y border-slate-800/80"
    >
      {/* Atmospheric dynamic radial lighting */}
      <div
        className="pointer-events-none sticky top-16 h-[calc(100vh-4rem)] overflow-hidden"
        style={{
          background: `radial-gradient(65% 55% at 55% 45%, ${current.glow}, transparent 75%)`,
          transition: "background 450ms ease",
        }}
      >
        <div className="h-full max-w-6xl mx-auto px-4 sm:px-6 flex flex-col justify-between py-8 sm:py-12 pointer-events-auto">
          {/* Top bar: Story controls */}
          <div className="flex flex-wrap items-center justify-between gap-3 text-xs">
            <div className="flex items-center gap-2.5">
              <span className="text-[#B8CAFF] font-semibold tracking-wider uppercase">
                Chapter {current.num} / 07 · {current.label}
              </span>
              <span className="text-slate-500 hidden sm:inline">Sample data</span>
            </div>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => {
                  setUserConfirmed(false);
                  setApproved(false);
                  setConfirmedQty(50);
                  jumpTo(0);
                }}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-700 bg-slate-900/70 text-slate-300 hover:text-white"
              >
                <RotateCcw size={13} /> Replay
              </button>
              <button
                type="button"
                onClick={() => {
                  setSkipped(true);
                  setChapter(6);
                }}
                className="px-3 py-1.5 rounded-lg border border-slate-700 bg-slate-900/70 text-slate-300 hover:text-white"
              >
                Skip
              </button>
            </div>
          </div>

          {/* Main Stage */}
          <div className="grid lg:grid-cols-12 gap-8 items-center my-auto">
            {/* Left narrative */}
            <div className="lg:col-span-5 grid gap-3">
              <h2 className="text-2xl sm:text-4xl font-bold tracking-tight leading-tight text-white">
                {current.title}
              </h2>
              <p className="text-sm sm:text-base text-slate-300 leading-relaxed">
                {current.copy}
              </p>
              <div className="flex flex-wrap gap-1.5 pt-2">
                {CHAPTERS.map((c, idx) => (
                  <button
                    key={c.id}
                    type="button"
                    onClick={() => jumpTo(idx)}
                    className={`px-2.5 py-1 rounded-md text-xs font-medium transition-colors ${
                      chapter === idx
                        ? "bg-[#315EFB] text-white"
                        : "bg-slate-900 text-slate-400 hover:text-white border border-slate-800"
                    }`}
                  >
                    {c.num}
                  </button>
                ))}
              </div>
            </div>

            {/* Right Living Order Artifact */}
            <div className="lg:col-span-7">
              <div
                className="rounded-2xl bg-[#10131A]/95 border border-slate-800 p-5 sm:p-7 shadow-2xl transition-transform duration-200"
                style={{
                  transform: `perspective(1200px) rotateX(${tiltX.toFixed(2)}deg) rotateY(${tiltY.toFixed(2)}deg)`,
                }}
              >
                <div className="flex items-center justify-between border-b border-slate-800 pb-3 mb-5 text-xs text-slate-400">
                  <span className="inline-flex items-center gap-2 font-medium text-slate-200">
                    <OrderPilotMark size={20} variant="brand" /> Living Order · Sample
                  </span>
                  <span className="tabular-nums">
                    {approved ? "Approved" : chapter >= 3 ? "Needs review" : "Incoming"}
                  </span>
                </div>

                {/* Chapter 1 & 2: Message + Correction */}
                {chapter <= 1 && (
                  <div className="grid gap-3.5">
                    <div className="rounded-xl bg-[#1C2029] border border-slate-700/70 p-4">
                      <div className="flex items-center gap-2 text-xs text-emerald-400 font-medium mb-2">
                        <MessageSquare size={14} /> Customer WhatsApp · 10:18 AM
                      </div>
                      <p className="text-base sm:text-lg text-slate-100 leading-relaxed">
                        &ldquo;Bhaiya, Havells 1.5 red wire 10 coil, Anchor Roma 6A switch{" "}
                        <span className={chapter === 1 ? "line-through text-slate-400" : "text-white font-semibold"}>
                          15 box
                        </span>{" "}
                        bhej dena.&rdquo;
                      </p>
                    </div>
                    {chapter === 1 && (
                      <div className="rounded-xl bg-amber-500/10 border border-amber-500/40 p-4 op-fade-up">
                        <div className="text-xs font-semibold text-amber-300 uppercase mb-1">
                          Follow-up correction · 10:21 AM
                        </div>
                        <p className="text-base sm:text-lg text-amber-100 font-medium">
                          &ldquo;Switch 15 nahi, <span className="text-white underline decoration-amber-400 font-bold">50 box</span> kar dena.&rdquo;
                        </p>
                      </div>
                    )}
                  </div>
                )}

                {/* Chapter 3: Structured Order Columns */}
                {chapter === 2 && (
                  <div className="overflow-x-auto op-fade-up">
                    <table className="w-full text-xs sm:text-sm text-left border-collapse">
                      <thead>
                        <tr className="border-b border-slate-800 text-slate-400">
                          <th className="py-2 pr-3">Product</th>
                          <th className="py-2 pr-3">Specification</th>
                          <th className="py-2 pr-3">Quantity</th>
                          <th className="py-2">Unit</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-800/80 text-slate-100">
                        <tr>
                          <td className="py-3 pr-3 font-medium">Havells Red Wire</td>
                          <td className="py-3 pr-3 text-slate-300">1.5 sqmm</td>
                          <td className="py-3 pr-3 tabular-nums font-semibold">10</td>
                          <td className="py-3">coil</td>
                        </tr>
                        <tr>
                          <td className="py-3 pr-3 font-medium">Anchor Roma Switch</td>
                          <td className="py-3 pr-3 text-slate-300">6A</td>
                          <td className="py-3 pr-3 tabular-nums font-semibold text-amber-300">15 → 50?</td>
                          <td className="py-3">box</td>
                        </tr>
                      </tbody>
                    </table>
                  </div>
                )}

                {/* Chapter 4: Interactive Human Review */}
                {chapter === 3 && (
                  <div className="grid sm:grid-cols-2 gap-4 text-xs op-fade-up">
                    <div className="rounded-xl bg-[#1C2029] border border-slate-700/70 p-4 grid gap-2">
                      <div className="text-slate-400 font-semibold">ORIGINAL MESSAGES</div>
                      <p className="text-slate-300">&ldquo;...Anchor Roma 6A switch 15 box bhej dena.&rdquo;</p>
                      <p className="text-amber-200 font-medium">&ldquo;Switch 15 nahi, 50 box kar dena.&rdquo;</p>
                    </div>
                    <div className="rounded-xl bg-[#1C2029] border border-amber-500/40 p-4 grid gap-3">
                      <div className="text-amber-300 font-semibold">CONFIRM QUANTITY</div>
                      <div className="text-sm font-medium text-white">Anchor Roma 6A Switch</div>
                      <div className="flex gap-2">
                        {([50, 15] as const).map((qty) => (
                          <button
                            key={qty}
                            type="button"
                            onClick={() => {
                              setConfirmedQty(qty);
                              setApproved(false);
                              setUserConfirmed(true);
                            }}
                            className={`px-3 py-1.5 rounded-lg border font-semibold tabular-nums ${
                              userConfirmed && confirmedQty === qty
                                ? "bg-[#315EFB] border-[#315EFB] text-white"
                                : "bg-slate-900 border-slate-700 text-slate-300"
                            }`}
                          >
                            Confirm {qty} box
                          </button>
                        ))}
                      </div>
                    </div>
                  </div>
                )}

                {/* Chapter 5: Approval */}
                {chapter === 4 && (
                  <div className="grid gap-4 op-fade-up">
                    <div className="rounded-xl bg-emerald-500/10 border border-emerald-500/40 p-5 flex flex-wrap items-center justify-between gap-4">
                      <div className="flex items-center gap-3">
                        <OrderPilotMark size={34} variant="brand" animated />
                        <div>
                          <div className="text-base font-semibold text-white">{approved ? "Order approved" : "Ready for approval"} · OP-0042</div>
                          <div className="text-xs text-emerald-300">
                            Havells 1.5 Red Wire (10 coil) · Anchor Roma 6A Switch ({confirmedQty} box)
                          </div>
                        </div>
                      </div>
                      <button
                        type="button"
                        onClick={() => {
                          setApproved(true);
                          jumpTo(5);
                        }}
                        className="px-4 py-2 rounded-lg bg-[#16815C] hover:bg-emerald-700 text-white text-xs font-semibold inline-flex items-center gap-1.5"
                      >
                        <Check size={14} /> {approved ? "Approved" : "Approve order"}
                      </button>
                    </div>
                  </div>
                )}

                {/* Chapter 6: Export Spreadsheet */}
                {chapter === 5 && (
                  <div className="grid gap-3 op-fade-up text-xs">
                    <div className="flex items-center justify-between text-emerald-300 font-semibold">
                      <span className="inline-flex items-center gap-1.5">
                        <FileSpreadsheet size={15} /> Order-OP-0042.xlsx · Structured Export
                      </span>
                      <span>Verified</span>
                    </div>
                    <div className="rounded-xl border border-slate-700 overflow-hidden">
                      <table className="w-full text-left border-collapse">
                        <thead className="bg-slate-900 text-slate-400">
                          <tr>
                            <th className="p-2.5">SKU</th>
                            <th className="p-2.5">Product</th>
                            <th className="p-2.5">Qty</th>
                            <th className="p-2.5">Unit</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-800 text-slate-200">
                          <tr>
                            <td className="p-2.5 font-mono">HAV-15R</td>
                            <td className="p-2.5">Havells 1.5 sqmm Red Wire</td>
                            <td className="p-2.5 tabular-nums">10</td>
                            <td className="p-2.5">coil</td>
                          </tr>
                          <tr>
                            <td className="p-2.5 font-mono">ANC-6A</td>
                            <td className="p-2.5">Anchor Roma 6A Switch</td>
                            <td className="p-2.5 tabular-nums">{confirmedQty}</td>
                            <td className="p-2.5">box</td>
                          </tr>
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}

                {/* Chapter 7: Final Result */}
                {chapter === 6 && (
                  <div className="grid gap-4 py-2 op-fade-up">
                    <div className="text-xl sm:text-2xl font-bold text-white">
                      Your next order could be this simple.
                    </div>
                    <p className="text-sm text-slate-300">
                      Every line checked against your catalogue, verified by your team, and exported cleanly.
                    </p>
                    <div className="flex flex-wrap gap-3">
                      <Link
                        href="/app"
                        className="inline-flex items-center gap-2 px-5 py-2.5 rounded-lg bg-[#315EFB] hover:bg-[#1746D8] text-white text-sm font-semibold"
                      >
                        Try OrderPilot <ArrowRight size={15} />
                      </Link>
                      <Link
                        href="/demo"
                        className="inline-flex items-center gap-2 px-5 py-2.5 rounded-lg border border-slate-700 text-slate-200 hover:bg-slate-800 text-sm font-medium"
                      >
                        Open interactive sandbox
                      </Link>
                    </div>
                  </div>
                )}
              </div>
            </div>
          </div>

          {/* Right-edge desktop chapter progress rail */}
          <div className="hidden xl:flex flex-col gap-2 fixed right-6 top-1/2 -translate-y-1/2 z-20">
            {CHAPTERS.map((c, idx) => (
              <button
                key={c.id}
                type="button"
                aria-label={`Chapter ${c.num}: ${c.label}`}
                onClick={() => jumpTo(idx)}
                className={`w-1.5 rounded-full transition-all ${
                  chapter === idx ? "h-6 bg-[#315EFB]" : "h-2 bg-slate-700 hover:bg-slate-500"
                }`}
              />
            ))}
          </div>

          {/* Bottom scroll cue */}
          <div className="flex items-center justify-between text-xs text-slate-500">
            <span>Scroll to advance · Click any chapter to jump</span>
            <span className="tabular-nums">{Math.round(progress * 100)}%</span>
          </div>
        </div>
      </div>

      {/* Scroll runway height for continuous 7-chapter progression */}
      <div className="h-[220vh]" aria-hidden="true" />
    </section>
  );
}
