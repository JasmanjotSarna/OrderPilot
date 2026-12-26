"use client";
import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { PublicFooter, PublicNav } from "../../components/public-shell";

export default function SolutionsPage() {
  return (
    <div className="min-h-screen bg-[#F7F8FA] text-[#151B27]">
      <PublicNav />
      <main className="max-w-6xl mx-auto px-4 sm:px-6 py-14 grid gap-10">
        <div className="max-w-3xl grid gap-3">
          <p className="text-xs font-semibold uppercase tracking-wider text-[#245BFF]">
            Solutions · Jaipur, Delhi NCR &amp; India
          </p>
          <h1 className="text-3xl sm:text-4xl font-bold text-[#101828]">
            Built for electrical wholesalers and distributors
          </h1>
          <p className="text-[#526071] text-base">
            Every role on your order desk gets clarity—without forcing your customers to change how they order on WhatsApp.
          </p>
        </div>

        <div className="grid md:grid-cols-3 gap-6">
          {[
            [
              "Business Owners",
              "See today's verified order value, spot missing catalogue prices, protect gross margins on quotations, and require approval before dispatch.",
            ],
            [
              "Order-Entry Operators",
              "Convert Hindi/Hinglish WhatsApp texts and attachments into structured lines on a single split-screen—no repetitive re-typing.",
            ],
            [
              "Sales Executives",
              "Generate GST-calculated quotations with customer-specific rate history and share branded PDF booklets in minutes.",
            ],
          ].map(([role, desc]) => (
            <div key={role} className="bg-white border border-[#E2E6EC] rounded-2xl p-6 grid gap-2.5">
              <h2 className="text-lg font-bold text-[#101828]">{role}</h2>
              <p className="text-sm text-[#526071] leading-relaxed">{desc}</p>
            </div>
          ))}
        </div>

        <div className="bg-white border border-[#E2E6EC] rounded-2xl p-6 sm:p-8 flex flex-wrap items-center justify-between gap-4">
          <div>
            <h3 className="text-xl font-bold text-[#101828]">See it with your own eyes</h3>
            <p className="text-sm text-[#526071] mt-1">Explore the 50-product fictional electrical wholesale workspace locally.</p>
          </div>
          <Link
            href="/app"
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-lg bg-[#245BFF] text-white font-medium hover:bg-[#1746D8]"
          >
            Open Local Demo Workspace <ArrowRight size={15} />
          </Link>
        </div>
      </main>
      <PublicFooter />
    </div>
  );
}
