import Link from "next/link";
import { PublicFooter, PublicNav } from "../../components/public-shell";

const TIERS = [
  { name: "Free Trial", price: "₹0", desc: "Limited trial orders in an isolated workspace.", cta: "Start trial" },
  { name: "Starter", price: "₹999/mo", desc: "For single-desk electrical wholesalers processing daily WhatsApp orders.", cta: "Get started" },
  { name: "Growth", price: "₹2,499/mo", desc: "Quotations, customer-specific aliases, and Product Booklet Studio.", cta: "Get started" },
  { name: "Professional", price: "₹4,999/mo", desc: "Multi-user teams, price lists, private margin tracking, and priority support.", cta: "Contact sales" },
];

export default function PricingPage() {
  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <PublicNav />
      <main className="max-w-6xl mx-auto px-4 sm:px-6 py-16 grid gap-10">
        <div className="max-w-2xl grid gap-2">
          <h1 className="text-3xl font-bold text-slate-950">Simple, transparent pricing</h1>
          <p className="text-slate-600">
            Proposed subscription plans for Indian wholesale distributors. Billing is not active during the local pilot phase.
          </p>
        </div>
        <div className="grid md:grid-cols-4 gap-5">
          {TIERS.map((t) => (
            <div key={t.name} className="bg-white border border-slate-200 rounded-xl p-6 flex flex-col justify-between gap-6">
              <div className="grid gap-2">
                <b className="text-slate-900">{t.name}</b>
                <div className="text-2xl font-bold text-slate-950">{t.price}</div>
                <p className="text-sm text-slate-600">{t.desc}</p>
              </div>
              <Link href="/signup" className="px-4 py-2 rounded-lg border border-slate-300 text-center text-sm font-medium hover:bg-slate-50">
                {t.cta}
              </Link>
            </div>
          ))}
        </div>
      </main>
      <PublicFooter />
    </div>
  );
}
