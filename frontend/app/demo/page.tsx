"use client";
import { useState } from "react";
import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { PublicFooter, PublicNav } from "../../components/public-shell";

const PRESETS = [
  {
    name: "Jaipur Distributor — Hinglish WhatsApp",
    raw: "Bhai Havells 1.5 red wire 10 coil, Polycab 2.5 black 5 bundle, Anchor Roma 6A switch 4 dabbe, 32A DP MCB 10 pcs bhej dena.",
    parsed: [
      { line: "Havells 1.5 sqmm Red Wire", qty: 10, unit: "coil", status: "Matched" },
      { line: "Polycab 2.5 sqmm Black Wire", qty: 5, unit: "bundle", status: "Matched" },
      { line: "Anchor Roma 6A Switch", qty: 4, unit: "dabbe", status: "Matched" },
      { line: "32A DP MCB", qty: 10, unit: "pcs", status: "Choose brand" },
    ],
  },
  {
    name: "Correction & Cancellation",
    raw: "32A DP MCB 10 pcs, sorry 10 nahi 15 karna, 9W bulb 50 pcs, 12W bulb 25 pcs, 12W cancel kar dena",
    parsed: [
      { line: "32A DP MCB", qty: 15, unit: "pcs", status: "Updated from 10 to 15" },
      { line: "Philips 9W LED Bulb", qty: 50, unit: "pcs", status: "Matched" },
    ],
  },
];

export default function DemoPage() {
  const [idx, setIdx] = useState(0);
  const current = PRESETS[idx];

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <PublicNav />
      <main className="max-w-5xl mx-auto px-4 sm:px-6 py-14 grid gap-8">
        <div className="grid gap-2">
          <h1 className="text-3xl font-bold text-slate-950">Interactive Product Sandbox</h1>
          <p className="text-slate-600">
            Select a fictional wholesale order to see how OrderPilot extracts quantities, applies corrections, and flags missing specifications.
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          {PRESETS.map((p, i) => (
            <button
              key={p.name}
              type="button"
              onClick={() => setIdx(i)}
              className={`px-4 py-2 rounded-lg text-sm font-medium border ${
                idx === i ? "bg-blue-600 text-white border-blue-600" : "bg-white text-slate-700 border-slate-200"
              }`}
            >
              {p.name}
            </button>
          ))}
        </div>

        <div className="grid md:grid-cols-2 gap-6">
          <div className="bg-white border border-slate-200 rounded-xl p-5 grid gap-3">
            <b className="text-sm text-slate-500 uppercase">Customer Message</b>
            <p className="text-base leading-relaxed text-slate-800">{current.raw}</p>
          </div>
          <div className="bg-white border border-slate-200 rounded-xl p-5 grid gap-3">
            <b className="text-sm text-slate-500 uppercase">Extracted Lines</b>
            <div className="divide-y divide-slate-100">
              {current.parsed.map((row) => (
                <div key={row.line} className="py-2.5 flex items-center justify-between text-sm">
                  <div>
                    <div className="font-medium text-slate-900">{row.line}</div>
                    <div className="text-xs text-slate-500">{row.qty} {row.unit}</div>
                  </div>
                  <span className="text-xs px-2 py-0.5 rounded bg-slate-100 text-slate-700">{row.status}</span>
                </div>
              ))}
            </div>
          </div>
        </div>

        <div className="bg-white border border-slate-200 rounded-xl p-6 flex flex-wrap items-center justify-between gap-4">
          <div>
            <b>Want to test with 50 fictional electrical products, quotations, and booklets?</b>
            <p className="text-sm text-slate-600">Open the isolated local demo workspace—no sign-up required in demo mode.</p>
          </div>
          <Link href="/app" className="px-5 py-2.5 rounded-lg bg-blue-600 text-white font-medium hover:bg-blue-700 inline-flex items-center gap-2">
            Launch Demo Workspace <ArrowRight size={16} />
          </Link>
        </div>
      </main>
      <PublicFooter />
    </div>
  );
}
