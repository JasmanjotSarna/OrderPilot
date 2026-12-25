"use client";
import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowRight, CheckCircle2, Send } from "lucide-react";
import { Button } from "../../components/ui/button";

const api = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

export default function OnboardingPage() {
  const router = useRouter();
  const [step, setStep] = useState(1);
  const [bizName, setBizName] = useState("Sarna Electricals Pvt Ltd");
  const [industry, setIndustry] = useState("Electrical Wholesale");
  const [phone, setPhone] = useState("");
  const [gstin, setGstin] = useState("");
  const [saving, setSaving] = useState(false);

  async function finishOnboarding() {
    setSaving(true);
    try {
      await fetch(`${api}/business-profile`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          legal_name: bizName,
          industry,
          phone: phone || null,
          gstin: gstin || null,
          branding: { primary_color: "#2563EB" },
        }),
      });
    } catch {}
    setSaving(false);
    router.push("/app");
  }

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col items-center px-4 py-12">
      <div className="w-full max-w-2xl bg-white border border-slate-200 rounded-xl p-8 grid gap-6">
        <div className="flex items-center justify-between border-b border-slate-200 pb-4">
          <Link href="/" className="flex items-center gap-2 font-bold text-slate-900">
            <span className="bg-blue-600 text-white p-1.5 rounded-lg inline-flex"><Send size={15} /></span>
            OrderPilot AI
          </Link>
          <span className="text-xs font-medium text-slate-500">Step {step} of 4</span>
        </div>

        {step === 1 && (
          <div className="grid gap-4">
            <h1 className="text-2xl font-bold text-slate-950">Welcome to OrderPilot</h1>
            <p className="text-sm text-slate-600">Let&apos;s set up your business details so they appear automatically on quotations and booklets.</p>
            <label>Legal or Trading Business Name<input value={bizName} onChange={(e) => setBizName(e.target.value)} /></label>
            <label>
              Industry
              <select value={industry} onChange={(e) => setIndustry(e.target.value)}>
                <option value="Electrical Wholesale">Electrical Wholesale &amp; Distribution</option>
                <option value="Switchgear & Cables">Switchgear, Wires &amp; Cables</option>
              </select>
            </label>
            <Button type="button" onClick={() => setStep(2)}>Continue <ArrowRight size={15} /></Button>
          </div>
        )}

        {step === 2 && (
          <div className="grid gap-4">
            <h2 className="text-xl font-bold text-slate-950">Contact &amp; Optional GSTIN</h2>
            <p className="text-sm text-slate-600">Optional fields can be updated anytime in Settings &rarr; Business Profile.</p>
            <label>Business Phone / WhatsApp<input value={phone} onChange={(e) => setPhone(e.target.value)} placeholder="+91 98110 00000" /></label>
            <label>GSTIN (optional)<input value={gstin} onChange={(e) => setGstin(e.target.value)} placeholder="08AAACS1234A1Z5" /></label>
            <div className="flex gap-3">
              <Button type="button" variant="outline" onClick={() => setStep(1)}>Back</Button>
              <Button type="button" onClick={() => setStep(3)}>Continue <ArrowRight size={15} /></Button>
            </div>
          </div>
        )}

        {step === 3 && (
          <div className="grid gap-4">
            <h2 className="text-xl font-bold text-slate-950">Catalogue &amp; Sample Data</h2>
            <p className="text-sm text-slate-600">
              In your workspace you can import your Excel/CSV catalogue in seconds or explore immediately with the built-in 50-product fictional electrical catalogue.
            </p>
            <div className="flex gap-3">
              <Button type="button" variant="outline" onClick={() => setStep(2)}>Back</Button>
              <Button type="button" onClick={() => setStep(4)}>Review &amp; Enter Workspace <ArrowRight size={15} /></Button>
            </div>
          </div>
        )}

        {step === 4 && (
          <div className="grid gap-4">
            <div className="flex items-center gap-2 text-emerald-700 font-semibold">
              <CheckCircle2 size={20} /> Ready to launch
            </div>
            <p className="text-sm text-slate-600">
              Business: <b>{bizName}</b> · Industry: <b>{industry}</b>
            </p>
            <div className="flex gap-3">
              <Button type="button" variant="outline" onClick={() => setStep(3)}>Back</Button>
              <Button type="button" disabled={saving} onClick={finishOnboarding}>
                {saving ? "Saving…" : "Open Workspace"} <ArrowRight size={15} />
              </Button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
