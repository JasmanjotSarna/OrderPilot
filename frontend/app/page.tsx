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
import { FirstVisitSplash } from "../components/brand";
import { ScrollStory } from "../components/scroll-story";

const SAMPLES = [
  {
    label: "WhatsApp Hinglish",
    text: "Bhai Havells 1.5 red wire 10 coil, Polycab 2.5 black 5 bundle, Anchor Roma 6A switch 4 dabbe, 32A DP MCB 10 pcs bhej dena.",
    lines: [
      { item: "Havells 1.5 sqmm Red Wire 90m", qty: "10 coil", status: "Matched", ok: true },
      { item: "Polycab 2.5 sqmm Black Wire 90m", qty: "5 bundle", status: "Matched", ok: true },
      { item: "Anchor Roma 6A 1-Way Switch", qty: "4 dabbe", status: "Matched", ok: true },
      { item: "32A Double Pole MCB", qty: "10 pcs", status: "Choose brand", ok: false },
    ],
  },
  {
    label: "Missing Quantity",
    text: "Schneider 32A DP MCB 10kA, Havells 2.5 sqmm blue wire 8 coil",
    lines: [
      { item: "Schneider 32A DP MCB C Curve 10kA", qty: "Missing", status: "Confirm quantity", ok: false },
      { item: "Havells 2.5 sqmm Blue Wire 90m", qty: "8 coil", status: "Matched", ok: true },
    ],
  },
  {
    label: "Quotation Enquiry",
    text: "Anchor Roma 6A switch 50 pcs, 16A socket 25 pcs ka quotation bhejna",
    lines: [
      { item: "Anchor Roma 6A 1-Way Switch", qty: "50 pcs", status: "₹45.00 / pcs", ok: true },
      { item: "Anchor Roma 16A Socket", qty: "25 pcs", status: "₹115.00 / pcs", ok: true },
    ],
  },
];

export default function HomePage() {
  const [sampleIdx, setSampleIdx] = useState(0);
  const active = SAMPLES[sampleIdx];

  return (
    <div className="min-h-screen bg-white text-slate-900">
      <FirstVisitSplash />
      <PublicNav />

      {/* Hero */}
      <section className="max-w-6xl mx-auto px-4 sm:px-6 pt-16 pb-20 grid lg:grid-cols-2 gap-12 items-center">
        <div className="grid gap-6">
          <div className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-blue-700 bg-blue-50 px-3 py-1 rounded-md w-fit">
            Built for Indian Electrical Wholesalers
          </div>
          <h1 className="text-4xl sm:text-5xl font-bold tracking-tight text-slate-950 leading-[1.1]">
            Every order. Under control.
          </h1>
          <p className="text-lg text-slate-600 leading-relaxed max-w-xl">
            Turn customer WhatsApp messages, handwritten photos, PDFs, and Excel sheets into
            organised, verified sales orders, professional quotations, and product booklets.
          </p>
          <div className="flex flex-wrap gap-3 pt-2">
            <Link
              href="/signup"
              className="inline-flex items-center gap-2 px-5 py-3 rounded-lg bg-blue-600 text-white font-medium hover:bg-blue-700 transition-colors"
            >
              Get started <ArrowRight size={16} />
            </Link>
            <Link
              href="/demo"
              className="inline-flex items-center gap-2 px-5 py-3 rounded-lg border border-slate-300 text-slate-800 font-medium hover:bg-slate-50 transition-colors"
            >
              Try interactive demo
            </Link>
          </div>
          <p className="text-xs text-slate-500">
            No missing quantities are ever guessed. Human approval is required before finalizing any order.
          </p>
        </div>

        {/* Interactive Hero Sandbox */}
        <div className="border border-slate-200 rounded-xl bg-slate-50 p-5 grid gap-4">
          <div className="flex flex-wrap gap-2">
            {SAMPLES.map((s, idx) => (
              <button
                key={s.label}
                type="button"
                onClick={() => setSampleIdx(idx)}
                className={`text-xs font-medium px-3 py-1.5 rounded-md border transition-colors ${
                  sampleIdx === idx
                    ? "bg-slate-900 text-white border-slate-900"
                    : "bg-white text-slate-700 border-slate-200 hover:border-slate-300"
                }`}
              >
                {s.label}
              </button>
            ))}
          </div>
          <div className="bg-white border border-slate-200 rounded-lg p-3.5 text-sm text-slate-700">
            <div className="text-xs font-semibold text-slate-400 uppercase mb-1">Customer message</div>
            {active.text}
          </div>
          <div className="bg-white border border-slate-200 rounded-lg divide-y divide-slate-100">
            <div className="px-3.5 py-2 text-xs font-semibold text-slate-500 flex justify-between">
              <span>Structured order lines</span>
              <span>{active.lines.length} items found</span>
            </div>
            {active.lines.map((ln) => (
              <div key={ln.item} className="px-3.5 py-2.5 flex items-center justify-between gap-3 text-sm">
                <div>
                  <div className="font-medium text-slate-900">{ln.item}</div>
                  <div className="text-xs text-slate-500">Qty: {ln.qty}</div>
                </div>
                <span
                  className={`text-xs font-medium px-2 py-0.5 rounded ${
                    ln.ok ? "bg-emerald-50 text-emerald-700" : "bg-amber-50 text-amber-700"
                  }`}
                >
                  {ln.status}
                </span>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* 5-Scene Scroll-Driven Story */}
      <div className="border-t border-slate-200 bg-slate-50">
        <ScrollStory />
      </div>

      {/* Customer Problems */}
      <section id="solutions" className="border-t border-slate-200 bg-slate-50 py-16 px-4 sm:px-6">
        <div className="max-w-6xl mx-auto grid gap-10">
          <div className="max-w-2xl grid gap-2">
            <h2 className="text-2xl sm:text-3xl font-bold text-slate-950">Built for how wholesale orders actually arrive</h2>
            <p className="text-slate-600">
              Distributors receive orders across informal Hindi/Hinglish chats, screenshots, scanned slips, and spreadsheets.
            </p>
          </div>
          <div className="grid md:grid-cols-4 gap-5">
            {[
              ["WhatsApp & Hinglish", "Understands trade terms like coil, bundle, dabbe, peti, 1.5 sqmm, DP MCB, and Devanagari digits."],
              ["Photos & PDFs", "Preprocesses WhatsApp screenshots and scanned purchase orders locally with clear quality warnings."],
              ["Spec Protection", "Never confuses 1.5 sqmm with 2.5 sqmm, 6A with 16A, or single pole with double pole."],
              ["Customer Aliases", "Remembers that 'Lal wali' means Havells 1.5 red for Sharma Traders and Polycab 2.5 for Verma."],
            ].map(([title, desc]) => (
              <div key={title} className="bg-white border border-slate-200 rounded-xl p-5 grid gap-2">
                <b className="text-slate-900">{title}</b>
                <p className="text-sm text-slate-600 leading-relaxed">{desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Product Showcase */}
      <section id="product" className="py-16 px-4 sm:px-6">
        <div className="max-w-6xl mx-auto grid gap-10">
          <div className="grid md:grid-cols-3 gap-6">
            <div id="quotations" className="border border-slate-200 rounded-xl p-6 grid gap-3">
              <FileText size={22} className="text-blue-600" />
              <h3 className="font-bold text-lg text-slate-900">Smart Quotations</h3>
              <p className="text-sm text-slate-600">
                Convert Hinglish enquiries into clean quotations with Decimal GST calculations, 4 PDF templates,
                private owner-only margins, and one-click conversion to sales orders.
              </p>
            </div>
            <div id="booklets" className="border border-slate-200 rounded-xl p-6 grid gap-3">
              <BookOpen size={22} className="text-blue-600" />
              <h3 className="font-bold text-lg text-slate-900">Product Booklet Studio</h3>
              <p className="text-sm text-slate-600">
                Generate branded PDF product catalogues and customer-specific price lists across 5 templates—with
                or without selling prices.
              </p>
            </div>
            <div className="border border-slate-200 rounded-xl p-6 grid gap-3">
              <FileSpreadsheet size={22} className="text-blue-600" />
              <h3 className="font-bold text-lg text-slate-900">Accounting-Ready Exports</h3>
              <p className="text-sm text-slate-600">
                Export approved orders to structured Excel, TallyPrime voucher Excel/XML, and printable Order Confirmation PDFs.
              </p>
            </div>
          </div>

          <div className="border border-slate-200 rounded-xl p-6 bg-slate-50 grid md:grid-cols-2 gap-6 items-center">
            <div className="grid gap-2">
              <div className="flex items-center gap-2 text-sm font-semibold text-blue-700">
                <MessageSquare size={16} /> Clarification &amp; Pilot Assistant
              </div>
              <h3 className="text-xl font-bold text-slate-900">Ask in English, Hindi, or Hinglish</h3>
              <p className="text-sm text-slate-600">
                Draft WhatsApp clarification messages when a customer forgets brand or pole configuration, or ask Pilot
                for pending order counts and missing catalogue prices.
              </p>
            </div>
            <div className="bg-white border border-slate-200 rounded-lg p-4 text-sm text-slate-700 grid gap-2">
              <div className="text-xs font-semibold text-slate-400">Sample clarification draft</div>
              <p>
                &ldquo;Namaste Gupta Ji, aapke order (OP-0020) ko process karne ke liye please 32A MCB ke liye brand aur
                SP/DP confirm kar dijiye. Quantity 10 pcs hai.&rdquo;
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* FAQ */}
      <section className="border-t border-slate-200 bg-slate-50 py-16 px-4 sm:px-6">
        <div className="max-w-4xl mx-auto grid gap-8">
          <h2 className="text-2xl font-bold text-slate-950">Frequently asked questions</h2>
          <div className="grid md:grid-cols-2 gap-6 text-sm">
            {[
              ["Do I need technical knowledge?", "No. Import your existing Excel/CSV catalogue, paste or upload orders, and approve on a single split-screen."],
              ["Can I review orders before approval?", "Yes. Human approval is mandatory. OrderPilot never auto-approves orders or invents missing quantities."],
              ["Does OrderPilot support Hindi & Hinglish?", "Yes. Common trade words, Devanagari digits, corrections, and cancellations are handled directly."],
              ["Is Tally compatibility verified?", "Excel and TallyPrime XML exports are implemented locally; live desktop TallyPrime import requires testing in your Tally company."],
            ].map(([q, a]) => (
              <div key={q} className="bg-white border border-slate-200 rounded-lg p-4 grid gap-1.5">
                <b className="text-slate-900">{q}</b>
                <p className="text-slate-600">{a}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Final CTA */}
      <section className="py-16 px-4 sm:px-6 text-center">
        <div className="max-w-2xl mx-auto grid gap-5">
          <h2 className="text-3xl font-bold text-slate-950">Ready to simplify your next order?</h2>
          <p className="text-slate-600">
            Explore the isolated local demo workspace with fictional electrical products and sample orders.
          </p>
          <div className="flex justify-center gap-3 flex-wrap">
            <Link href="/app" className="px-5 py-3 rounded-lg bg-blue-600 text-white font-medium hover:bg-blue-700 inline-flex items-center gap-2">
              <ShieldCheck size={17} /> Explore OrderPilot Workspace
            </Link>
            <Link href="/demo" className="px-5 py-3 rounded-lg border border-slate-300 text-slate-800 font-medium hover:bg-slate-50 inline-flex items-center gap-2">
              <Check size={17} /> Try Interactive Sandbox
            </Link>
          </div>
        </div>
      </section>

      <PublicFooter />
    </div>
  );
}
