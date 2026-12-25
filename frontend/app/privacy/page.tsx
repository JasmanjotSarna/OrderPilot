import { PublicFooter, PublicNav } from "../../components/public-shell";

export default function PrivacyPage() {
  return (
    <div className="min-h-screen bg-white text-slate-900">
      <PublicNav />
      <main className="max-w-3xl mx-auto px-4 sm:px-6 py-14 grid gap-4 text-sm text-slate-700 leading-relaxed">
        <h1 className="text-3xl font-bold text-slate-950">Privacy Policy</h1>
        <p>OrderPilot AI isolates each business workspace using strict tenant scoping and PostgreSQL Row-Level Security.</p>
        <p>Uploaded purchase orders and images are stored in private storage and are never transmitted to external AI providers unless explicitly enabled and authorized by the workspace owner.</p>
      </main>
      <PublicFooter />
    </div>
  );
}
