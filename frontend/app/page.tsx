"use client";
import { useState } from "react";
import Link from "next/link";
import {
  ArrowRight,
  BookOpen,
  Check,
  FileSpreadsheet,
  FileText,
  MessageSquare,
  ShieldCheck,
} from "lucide-react";
import { PublicFooter, PublicNav } from "../components/public-shell";
import { ScrollStory } from "../components/scroll-story";
import { PilotAvatar } from "../components/brand";

const SANDBOX_PRESETS = [
  {
    label: "Hinglish WhatsApp",
    raw: "Bhaiya, Havells 1.5 red wire 10 coil, Anchor Roma 6A switch 50 box, 32A DP MCB 15 pcs bhej dena.",
    lines: [
      { item: "Havells Life Line 1.5 sqmm Red Wire", qty: "10 coil", match: "Matched", ok: true },
      { item: "Anchor Roma Classic 6A Switch", qty: "50 box", match: "Matched", ok: true },
      { item: "32A Double Pole MCB", qty: "15 pcs", match: "Choose brand", ok: false },
    ],
  },
  {
    label: "Incomplete Order",
    raw: "Schneider 32A DP MCB 10kA, Havells 2.5 sqmm blue wire 8 coil",
    lines: [
      { item: "Schneider 32A DP MCB 10kA", qty: "Missing", match: "Confirm quantity", ok: false },
      { item: "Havells 2.5 sqmm Blue Wire", qty: "8 coil", match: "Matched", ok: true },
    ],
  },
  {
    label: "Quotation Enquiry",
    raw: "Polycab 2.5 black 12 bundle, Philips 9W LED bulb 50 pcs ka rate bhejna",
    lines: [
      { item: "Polycab 2.5 sqmm Black Wire", qty: "12 bundle", match: "₹1,840 / bundle", ok: true },
      { item: "Philips 9W B22 LED Bulb", qty: "50 pcs", match: "₹78 / pc", ok: true },
    ],
  },
];

const FEATURE_ROWS = [
  {
    id: "capture",
    tag: "01 · Capture",
    heading: "Every format lands in one review desk",
    body: "Paste WhatsApp Hindi/Hinglish chats, drop Excel/CSV sheets, upload digital PDFs, or attach photos. Handwritten slips flag uncertain lines rather than guessing.",
    detail: "Supports: WhatsApp text · Hindi/Hinglish · Excel (.xlsx) · CSV · Digital PDF · Order photos",
  },
  {
    id: "review",
    tag: "02 · Human Review",
    heading: "Side-by-side verification with zero silent edits",
    body: "Your team sees the original message next to every extracted item. Missing quantities block approval until confirmed, and customer nicknames stay isolated per buyer.",
    detail: "Protects wire gauges (1.5 vs 2.5 sqmm), ampere ratings (6A vs 16A), and pole counts (SP vs DP).",
  },
  {
    id: "quotations",
    tag: "03 · Quotations & Booklets",
    heading: "Send quotations and branded catalogues in minutes",
    body: "Generate GST-calculated quotations with owner-only margin visibility and 4 PDF templates, or publish shareable Product Booklets directly from your catalogue.",
    detail: "Accepted quotations convert to orders with negotiated rates preserved.",
  },
];

export default function HomePage() {
  const [presetIdx, setPresetIdx] = useState(0);
  const [featureIdx, setFeatureIdx] = useState(0);
  const activePreset = SANDBOX_PRESETS[presetIdx];
  const activeFeature = FEATURE_ROWS[featureIdx];

  return (
    <div className="min-h-screen bg-[#080B12] text-white">
      <PublicNav />

      {/* Atmospheric Midnight Hero */}
      <section
        className="relative overflow-hidden border-b border-slate-800/80"
        style={{
          background:
            "radial-gradient(60% 55% at 72% 35%, rgba(49, 94, 251, 0.22), transparent 72%), #080B12",
        }}
      >
        <div className="max-w-6xl mx-auto px-4 sm:px-6 pt-12 pb-24 sm:pt-14 sm:pb-20 grid lg:grid-cols-12 gap-10 items-center">
          <div className="lg:col-span-6 grid gap-6">
            <p className="text-xs font-semibold uppercase tracking-widest text-[#B8CAFF]">
              Built for Indian wholesalers and distributors
            </p>
            <h1 className="text-4xl sm:text-6xl font-bold tracking-tight text-white leading-[1.05]">
              Messy orders.
              <br />
              Beautifully organised.
            </h1>
            <p className="text-base sm:text-lg text-slate-300 leading-relaxed max-w-xl">
              Turn customer messages into organised orders. Check products, confirm quantities and export approved orders to Excel.
            </p>
            <div className="flex flex-wrap items-center gap-3 pt-1">
              <a
                href="#live-demo"
                className="inline-flex items-center gap-2 px-5 py-3 rounded-lg bg-[#315EFB] text-white font-semibold hover:bg-[#1746D8] transition-colors"
              >
                Try a sample order <ArrowRight size={16} />
              </a>
              <a
                href="#story"
                className="inline-flex items-center gap-2 px-5 py-3 rounded-lg border border-slate-700 bg-slate-900/60 text-slate-100 font-medium hover:bg-slate-800 transition-colors"
              >
                See how it works
              </a>
            </div>
            <p className="text-xs text-slate-400">
              Every Order Matters. Explore with sample data—no sign-up required.
            </p>
          </div>

          {/* Spatial Hero Visual Composition */}
          <div className="lg:col-span-6 relative grid gap-3.5">
            <div className="rounded-2xl bg-[#10131A] border border-slate-800 p-5 shadow-2xl grid gap-4">
              <div className="flex items-center justify-between text-xs text-slate-400 border-b border-slate-800 pb-3">
                <span className="inline-flex items-center gap-1.5 text-emerald-400 font-medium">
                  <MessageSquare size={14} /> Incoming WhatsApp Order
                </span>
                <span>Sample</span>
              </div>
              <div className="rounded-xl bg-[#1C2029] border border-slate-700/70 p-3.5 text-sm text-slate-200 leading-relaxed">
                &ldquo;Bhaiya, Havells 1.5 red wire 10 coil, Anchor Roma 6A switch 50 box, aur 32A DP MCB 15 pcs bhej dena.&rdquo;
              </div>
              <div className="grid gap-2 text-xs">
                <div className="flex items-center justify-between rounded-lg bg-slate-900/90 border border-slate-800 px-3.5 py-2.5">
                  <span>Havells 1.5 sqmm Red Wire · <b className="tabular-nums">10 coil</b></span>
                  <span className="text-emerald-400 font-medium">Matched</span>
                </div>
                <div className="flex items-center justify-between rounded-lg bg-slate-900/90 border border-slate-800 px-3.5 py-2.5">
                  <span>Anchor Roma 6A Switch · <b className="tabular-nums">50 box</b></span>
                  <span className="text-emerald-400 font-medium">Confirmed</span>
                </div>
                <div className="flex items-center justify-between rounded-lg bg-slate-900/90 border border-amber-500/40 px-3.5 py-2.5">
                  <span>32A DP MCB · <b className="tabular-nums">15 pcs</b></span>
                  <span className="text-amber-300 font-medium">Choose brand</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* 7-Chapter Continuous Scroll Story */}
      <ScrollStory />

      {/* Live Interactive Sandbox */}
      <section id="live-demo" className="bg-[#FCFBF8] text-[#10131A] py-20 px-4 sm:px-6 border-b border-slate-200">
        <div className="max-w-6xl mx-auto grid gap-8">
          <div className="max-w-2xl grid gap-2">
            <p className="text-xs font-semibold uppercase tracking-wider text-[#315EFB]">
              Interactive Sandbox · Sample data
            </p>
            <h2 className="text-3xl sm:text-4xl font-bold tracking-tight">
              Test how OrderPilot structures real messages
            </h2>
            <p className="text-slate-600 text-sm sm:text-base">
              Select a synthetic wholesale order below to see matched items, missing fields, and review prompts.
            </p>
          </div>

          <div className="grid lg:grid-cols-12 gap-6 items-stretch">
            <div className="lg:col-span-5 bg-white border border-slate-200 rounded-2xl p-5 grid gap-4 content-between">
              <div className="grid gap-3">
                <div className="flex flex-wrap gap-1.5">
                  {SANDBOX_PRESETS.map((p, idx) => (
                    <button
                      key={p.label}
                      type="button"
                      onClick={() => setPresetIdx(idx)}
                      className={`text-xs font-medium px-3 py-1.5 rounded-lg border transition-colors ${
                        presetIdx === idx
                          ? "bg-[#10131A] text-white border-[#10131A]"
                          : "bg-slate-50 text-slate-700 border-slate-200 hover:border-slate-300"
                      }`}
                    >
                      {p.label}
                    </button>
                  ))}
                </div>
                <div className="rounded-xl bg-[#F7F8FA] border border-slate-200 p-4 text-sm leading-relaxed">
                  &ldquo;{activePreset.raw}&rdquo;
                </div>
              </div>
              <Link
                href="/app"
                className="inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-lg bg-[#315EFB] text-white text-sm font-semibold hover:bg-[#1746D8]"
              >
                Open full demo workspace <ArrowRight size={15} />
              </Link>
            </div>

            <div className="lg:col-span-7 bg-white border border-slate-200 rounded-2xl divide-y divide-slate-100">
              <div className="px-5 py-3 text-xs font-semibold text-slate-500 flex justify-between">
                <span>Structured order lines</span>
                <span>{activePreset.lines.length} items</span>
              </div>
              {activePreset.lines.map((ln) => (
                <div key={ln.item} className="px-5 py-4 flex items-center justify-between gap-3 text-sm">
                  <div>
                    <div className="font-semibold text-[#10131A]">{ln.item}</div>
                    <div className="text-xs text-slate-500 tabular-nums mt-0.5">Qty: {ln.qty}</div>
                  </div>
                  <span
                    className={`text-xs font-semibold px-2.5 py-1 rounded-md ${
                      ln.ok ? "bg-emerald-50 text-[#16815C]" : "bg-amber-50 text-[#B56A12]"
                    }`}
                  >
                    {ln.match}
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* Asymmetric Editorial Feature Explorer */}
      <section className="bg-white text-[#10131A] py-20 px-4 sm:px-6 border-b border-slate-200">
        <div className="max-w-6xl mx-auto grid lg:grid-cols-12 gap-10 items-start">
          <div className="lg:col-span-5 grid gap-2">
            <p className="text-xs font-semibold uppercase tracking-wider text-[#315EFB] mb-1">
              Capabilities
            </p>
            {FEATURE_ROWS.map((row, idx) => (
              <button
                key={row.id}
                type="button"
                onClick={() => setFeatureIdx(idx)}
                className={`text-left p-4 rounded-xl border transition-colors ${
                  featureIdx === idx
                    ? "bg-[#F7F8FA] border-[#315EFB]"
                    : "bg-white border-transparent hover:bg-slate-50"
                }`}
              >
                <div className="text-xs font-semibold text-[#315EFB]">{row.tag}</div>
                <div className="text-lg font-bold text-[#10131A] mt-0.5">{row.heading}</div>
              </button>
            ))}
          </div>

          <div className="lg:col-span-7 bg-[#080B12] text-white rounded-2xl p-7 sm:p-9 grid gap-5">
            <div className="text-xs font-semibold uppercase tracking-wider text-[#B8CAFF]">
              {activeFeature.tag}
            </div>
            <h3 className="text-2xl sm:text-3xl font-bold leading-snug">{activeFeature.heading}</h3>
            <p className="text-slate-300 text-sm sm:text-base leading-relaxed">{activeFeature.body}</p>
            <div className="rounded-xl bg-[#10131A] border border-slate-800 p-4 text-xs text-slate-300">
              {activeFeature.detail}
            </div>
            <div className="flex flex-wrap gap-3 pt-1">
              <Link
                href="/product"
                className="inline-flex items-center gap-2 text-sm font-semibold text-[#B8CAFF] hover:text-white"
              >
                Explore 7-stage product tour <ArrowRight size={15} />
              </Link>
            </div>
          </div>
        </div>
      </section>

      {/* Pilot & Trust */}
      <section className="bg-[#F7F8FA] text-[#10131A] py-20 px-4 sm:px-6">
        <div className="max-w-6xl mx-auto grid gap-14">
          <div className="bg-white border border-slate-200 rounded-2xl p-6 sm:p-8 grid md:grid-cols-12 gap-8 items-center">
            <div className="md:col-span-6 grid gap-3">
              <div className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-[#315EFB]">
                <PilotAvatar state="presenting" size={24} /> Ask Pilot
              </div>
              <h2 className="text-2xl font-bold">A built-in colleague for your order desk</h2>
              <p className="text-sm text-slate-600 leading-relaxed">
                Ask in English, Hindi, or Hinglish for pending orders, missing prices, or customer order history. Pilot reads your verified database and never approves orders on its own.
              </p>
            </div>
            <div className="md:col-span-6 grid gap-2.5 text-xs">
              <div className="bg-[#315EFB] text-white rounded-xl px-4 py-3 ml-8">
                &ldquo;Which orders still need my attention?&rdquo;
              </div>
              <div className="bg-[#F7F8FA] border border-slate-200 rounded-xl px-4 py-3 mr-6 grid gap-1.5">
                <p>Three orders need review. Two have unmatched products and one is missing a quantity.</p>
                <Link href="/app" className="text-[#315EFB] font-semibold inline-flex items-center gap-1">
                  Open review queue <ArrowRight size={12} />
                </Link>
              </div>
            </div>
          </div>

          <div className="grid md:grid-cols-4 gap-4 text-xs">
            {[
              [ShieldCheck, "Mandatory human approval", "Nothing is finalized or exported without explicit confirmation."],
              [FileSpreadsheet, "Excel & formatted exports", "Export approved orders to Excel or TallyPrime-formatted files (live TallyPrime import verification is pending)."],
              [BookOpen, "Catalogue & Booklets", "Keep SKUs isolated per business and publish branded price lists."],
              [Check, "Honest OCR limits", "Handwritten or blurry photos flag items for verification instead of guessing."],
            ].map(([Icon, title, desc]) => {
              const Comp = Icon as typeof Check;
              return (
                <div key={title as string} className="bg-white border border-slate-200 rounded-xl p-5 grid gap-1.5">
                  <Comp size={16} className="text-[#315EFB]" />
                  <b className="text-sm text-[#10131A]">{title as string}</b>
                  <p className="text-slate-600 leading-relaxed">{desc as string}</p>
                </div>
              );
            })}
          </div>

          <div className="grid md:grid-cols-2 gap-4 text-sm">
            {[
              ["Do I need technical knowledge?", "No. Import your existing Excel/CSV catalogue, paste or upload an order, and approve on one split screen."],
              ["Can I use my existing Excel catalogue?", "Yes. Select your worksheet, map SKU/name/unit/price columns, resolve duplicates, and import."],
              ["Does OrderPilot support Hindi & Hinglish?", "Yes. Trade units (coil, bundle, dabbe, peti), Devanagari digits, and customer clarifications in Hindi/Hinglish are supported."],
              ["Is Tally desktop import verified?", "Excel and TallyPrime XML exports are generated locally; live TallyPrime desktop import still requires testing against your company file."],
            ].map(([q, a]) => (
              <div key={q} className="bg-white border border-slate-200 rounded-xl p-5 grid gap-1.5">
                <b className="text-[#10131A]">{q}</b>
                <p className="text-slate-600 text-sm leading-relaxed">{a}</p>
              </div>
            ))}
          </div>

          <div className="bg-[#080B12] text-white rounded-2xl p-8 sm:p-10 flex flex-wrap items-center justify-between gap-6">
            <div className="grid gap-1.5">
              <h2 className="text-2xl sm:text-3xl font-bold">Ready for your next order?</h2>
              <p className="text-slate-300 text-sm">Explore with sample data or set up your workspace.</p>
            </div>
            <div className="flex flex-wrap gap-3">
              <Link
                href="/demo"
                className="inline-flex items-center gap-2 px-5 py-3 rounded-lg bg-[#315EFB] text-white font-semibold hover:bg-[#1746D8]"
              >
                Try a sample order <ArrowRight size={16} />
              </Link>
              <Link
                href="/signup"
                className="inline-flex items-center gap-2 px-5 py-3 rounded-lg border border-slate-700 text-white font-medium hover:bg-slate-800"
              >
                Get started
              </Link>
            </div>
          </div>
        </div>
      </section>

      <PublicFooter />
    </div>
  );
}
