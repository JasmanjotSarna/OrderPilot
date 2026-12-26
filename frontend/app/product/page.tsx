"use client";
import { useState } from "react";
import Link from "next/link";
import { ArrowRight, Check } from "lucide-react";
import { PublicFooter, PublicNav } from "../../components/public-shell";

const STAGES = [
  {
    id: "capture",
    num: "01",
    name: "Capture",
    problem: "Orders arrive scattered across WhatsApp chats, photos, PDFs, and spreadsheets.",
    capability: "Paste text, press Ctrl+V for screenshots, or upload CSV, Excel, PDF, and images in one place.",
    result: "Every incoming enquiry is preserved with its original attachment for auditability.",
    sample: "Input: 'Havells 1.5 red wire 10 coil, 32A DP MCB 15 pcs' · Source preserved",
  },
  {
    id: "match",
    num: "02",
    name: "Match",
    problem: "Informal nicknames and missing specs cause wrong brand or gauge dispatches.",
    capability: "Matches against your business catalogue and customer-specific aliases while protecting gauges and pole counts.",
    result: "Confident matches link automatically; uncertain items are flagged for review.",
    sample: "'32A DP MCB' -> Presents Schneider & Havells candidates instead of guessing",
  },
  {
    id: "review",
    num: "03",
    name: "Review",
    problem: "Switching tabs between WhatsApp and billing software wastes time and causes errors.",
    capability: "Split-screen workspace pairs the original message or zoomed/rotated image with editable structured rows.",
    result: "Operators resolve exceptions faster using keyboard shortcuts and issue filters.",
    sample: "Left: Zoomable PO image · Right: Quantity, Unit & Catalogue selector",
  },
  {
    id: "approve",
    num: "04",
    name: "Approve",
    problem: "Unverified edits or missing quantities slip into dispatch.",
    capability: "Mandatory human approval locks an immutable snapshot of products, quantities, and agreed rates.",
    result: "Clear accountability with full revision and correction history.",
    sample: "Blocked if any line is missing quantity or unresolved product",
  },
  {
    id: "export",
    num: "05",
    name: "Export",
    problem: "Re-typing approved orders into accounting software doubles manual effort.",
    capability: "Generate standard Excel, TallyPrime-formatted Excel, Tally XML vouchers, and Order Confirmation PDFs. Tally desktop compatibility is unverified.",
    result: "Ready for your accounting workflow without re-keying line items.",
    sample: "Downloads: Order-OP-0042.xlsx · Confirmation-OP-0042.pdf",
  },
  {
    id: "quotations",
    num: "06",
    name: "Create quotations",
    problem: "Preparing GST quotations manually slows down customer response.",
    capability: "Decimal-accurate quotation editor with customer price history, owner-only margin calculator, and 4 PDF templates.",
    result: "Accepted quotations convert into sales orders with negotiated rates preserved.",
    sample: "Draft -> Finalized -> Sent -> Accepted -> Converted to Order",
  },
  {
    id: "booklets",
    num: "07",
    name: "Share catalogues",
    problem: "Sharing updated product lists and customer rates takes hours of formatting.",
    capability: "Booklet Studio builds branded PDF product catalogues and price lists directly from your catalogue.",
    result: "Up-to-date PDFs ready to share with buyers on WhatsApp.",
    sample: "5 templates · Optional pricing · Custom cover & business branding",
  },
];

export default function ProductPage() {
  const [selected, setSelected] = useState(0);
  const current = STAGES[selected];

  return (
    <div className="min-h-screen bg-[#F7F8FA] text-[#151B27]">
      <PublicNav />
      <main className="max-w-6xl mx-auto px-4 sm:px-6 py-14 grid gap-10">
        <div className="max-w-3xl grid gap-3">
          <p className="text-xs font-semibold uppercase tracking-wider text-[#245BFF]">
            Product Tour
          </p>
          <h1 className="text-3xl sm:text-4xl font-bold text-[#101828]">
            One connected flow from enquiry to export
          </h1>
          <p className="text-[#526071] text-base">
            Jump between the 7 core stages of OrderPilot to see how wholesale teams capture, verify, quote, and export orders.
          </p>
        </div>

        {/* Interactive Progress Selector */}
        <div className="flex flex-wrap gap-2">
          {STAGES.map((st, idx) => (
            <button
              key={st.id}
              id={st.id}
              type="button"
              onClick={() => setSelected(idx)}
              className={`px-3.5 py-2 rounded-lg text-xs font-semibold border transition-colors ${
                selected === idx
                  ? "bg-[#245BFF] text-white border-[#245BFF]"
                  : "bg-white text-[#526071] border-[#E2E6EC] hover:border-slate-300"
              }`}
            >
              {st.num} {st.name}
            </button>
          ))}
        </div>

        {/* Active Stage Detail */}
        <div className="bg-white border border-[#E2E6EC] rounded-2xl p-6 sm:p-8 grid lg:grid-cols-12 gap-8 items-center">
          <div className="lg:col-span-7 grid gap-4">
            <div className="text-xs font-semibold text-[#245BFF]">
              STAGE {current.num} · {current.name.toUpperCase()}
            </div>
            <h2 className="text-2xl font-bold text-[#101828]">{current.capability}</h2>
            <div className="grid gap-3 text-sm">
              <div className="bg-[#F7F8FA] border border-[#E2E6EC] rounded-lg p-3.5">
                <b className="text-[#101828] block mb-0.5">The problem</b>
                <span className="text-[#526071]">{current.problem}</span>
              </div>
              <div className="bg-emerald-50/60 border border-emerald-200 rounded-lg p-3.5">
                <b className="text-[#087A55] inline-flex items-center gap-1.5 mb-0.5">
                  <Check size={14} /> The result
                </b>
                <span className="text-[#151B27] block">{current.result}</span>
              </div>
            </div>
          </div>
          <div className="lg:col-span-5 bg-[#0B1220] text-white rounded-xl p-6 grid gap-4">
            <div className="text-xs text-slate-400 uppercase tracking-wider">Sample behaviour</div>
            <div className="text-sm text-slate-100 leading-relaxed font-mono bg-slate-900 border border-slate-800 rounded-lg p-4">
              {current.sample}
            </div>
            <Link
              href="/demo"
              className="inline-flex items-center gap-2 text-xs font-semibold text-blue-400 hover:text-blue-300"
            >
              Try in interactive sandbox <ArrowRight size={13} />
            </Link>
          </div>
        </div>
      </main>
      <PublicFooter />
    </div>
  );
}
