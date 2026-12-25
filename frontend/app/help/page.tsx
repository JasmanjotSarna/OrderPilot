"use client";
import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { PublicFooter, PublicNav } from "../../components/public-shell";

const TOPICS = [
  ["1. Importing your Excel / CSV catalogue", "Go to Product catalogue → Import catalogue. Download the template or upload your own sheet, select the worksheet, map SKU/name/unit/price columns, and resolve any duplicate SKUs before confirming."],
  ["2. Processing WhatsApp & Hinglish orders", "Open New order, choose or type a customer name, and paste the WhatsApp message (or press Ctrl+V for a screenshot, or upload PDF/Excel/CSV). Click Read order to match products."],
  ["3. Reviewing uncertain items & quantities", "OrderPilot never invents missing quantities or silently swaps electrical specs (1.5 vs 2.5 sqmm, SP vs DP). Use the split-screen Review view to confirm uncertain lines before clicking Approve."],
  ["4. Creating quotations & product booklets", "Use Quotations to turn an enquiry into a GST-calculated quote (owner-only margin stays hidden from customer PDFs), and Booklet Studio to publish branded PDF price lists."],
  ["5. Exporting approved orders", "Once approved, download standard Excel, TallyPrime-formatted Excel, Tally XML, or an Order Confirmation PDF. Always test Tally imports on a sample company file first."],
];

export default function HelpPage() {
  return (
    <div className="min-h-screen bg-[#F7F8FA] text-[#10131A]">
      <PublicNav />
      <main className="max-w-4xl mx-auto px-4 sm:px-6 py-14 grid gap-8">
        <div className="grid gap-2">
          <p className="text-xs font-semibold uppercase tracking-wider text-[#315EFB]">Help Centre</p>
          <h1 className="text-3xl sm:text-4xl font-bold">Getting started with OrderPilot</h1>
          <p className="text-slate-600 text-sm sm:text-base">
            Practical guides for business owners, sales executives, and order-entry operators.
          </p>
        </div>

        <div className="grid gap-4">
          {TOPICS.map(([title, body]) => (
            <div key={title} className="bg-white border border-slate-200 rounded-xl p-6 grid gap-2">
              <h2 className="text-lg font-bold text-[#10131A]">{title}</h2>
              <p className="text-sm text-slate-600 leading-relaxed">{body}</p>
            </div>
          ))}
        </div>

        <div className="bg-white border border-slate-200 rounded-xl p-6 flex flex-wrap items-center justify-between gap-4">
          <div className="text-sm text-slate-700">
            Want to practice with 50 fictional electrical products and 20 sample orders?
          </div>
          <Link
            href="/app"
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-lg bg-[#315EFB] text-white text-sm font-semibold hover:bg-[#1746D8]"
          >
            Open Local Demo Workspace <ArrowRight size={15} />
          </Link>
        </div>
      </main>
      <PublicFooter />
    </div>
  );
}
