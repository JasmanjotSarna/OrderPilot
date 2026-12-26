"use client";
import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowRight, CheckCircle2 } from "lucide-react";
import { OrderPilotLogo } from "../../components/brand";
import { Button } from "../../components/ui/button";

const api = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

export default function OnboardingPage() {
  const router = useRouter();
  const [step, setStep] = useState(1);
  const [bizName, setBizName] = useState("Sarna Electricals Pvt Ltd");
  const [industry, setIndustry] = useState("Electrical Wholesale");
  const [catChoice, setCatChoice] = useState<"sample" | "import">("sample");
  const [saving, setSaving] = useState(false);
  const [savedOk, setSavedOk] = useState(false);
  const [err, setErr] = useState("");

  async function finishOnboarding() {
    if (!bizName.trim()) {
      setErr("Enter your business name to continue.");
      setStep(1);
      return;
    }
    setSaving(true);
    setErr("");
    try {
      const headers: Record<string, string> = { "Content-Type": "application/json" };
      const token = sessionStorage.getItem("op_token");
      const bid = sessionStorage.getItem("op_bid");
      if (token && bid) {
        headers.Authorization = "Bearer " + token;
        headers["X-Business-ID"] = bid;
      }
      const r = await fetch(`${api}/business-profile`, {
        method: "PUT",
        headers,
        body: JSON.stringify({
          legal_name: bizName.trim(),
          industry,
          branding: { primary_color: "#245BFF" },
        }),
      });
      if (!r.ok) {
        const body = await r.json().catch(() => ({}));
        throw Error(
          typeof body.detail === "string"
            ? body.detail
            : "We couldn't save your business profile. Your entries are still here—please try again.",
        );
      }
      setSavedOk(true);
      router.push("/app");
    } catch (ex) {
      setErr(
        (ex as Error).message ||
          "Could not reach the backend server. Your entries are preserved—retry or open the local demo.",
      );
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="min-h-screen bg-[#F7F8FA] flex flex-col items-center px-4 py-12">
      <div className="w-full max-w-2xl bg-white border border-[#E2E6EC] rounded-2xl p-6 sm:p-8 grid gap-6 shadow-xs">
        <div className="flex items-center justify-between border-b border-[#E2E6EC] pb-4">
          <Link href="/" className="inline-flex items-center">
            <OrderPilotLogo />
          </Link>
          <span className="text-xs font-medium text-[#526071]">Step {step} of 4</span>
        </div>

        {err && (
          <div role="alert" className="text-sm text-[#C73535] bg-red-50 border border-red-200 rounded-lg px-3.5 py-2.5 flex items-center justify-between gap-3">
            <span>{err}</span>
            <button type="button" onClick={finishOnboarding} className="text-xs font-semibold underline shrink-0">
              Retry
            </button>
          </div>
        )}

        {savedOk && (
          <div role="status" className="text-sm text-[#087A55] bg-emerald-50 border border-emerald-200 rounded-lg px-3.5 py-2.5">
            Business profile saved. Opening workspace…
          </div>
        )}

        {step === 1 && (
          <div className="grid gap-4">
            <h1 className="text-2xl font-bold text-[#101828]">Tell us about your business</h1>
            <p className="text-sm text-[#526071]">
              Your business name appears on quotations, order confirmations, and product booklets. Optional details like GSTIN can be added later in Settings.
            </p>
            <label>
              Legal or Trading Business Name
              <input value={bizName} onChange={(e) => setBizName(e.target.value)} required />
            </label>
            <label>
              Business Type
              <select value={industry} onChange={(e) => setIndustry(e.target.value)}>
                <option value="Electrical Wholesale">Electrical Wholesale &amp; Distribution</option>
                <option value="Switchgear & Cables">Switchgear, Wires &amp; Cables</option>
                <option value="General Wholesale">General Wholesale Trading</option>
              </select>
            </label>
            <div className="flex justify-between items-center pt-1">
              <Link href="/app" className="text-xs text-[#526071] hover:text-[#101828]">
                Skip setup for now
              </Link>
              <Button type="button" onClick={() => setStep(2)}>
                Continue <ArrowRight size={15} />
              </Button>
            </div>
          </div>
        )}

        {step === 2 && (
          <div className="grid gap-4">
            <h2 className="text-xl font-bold text-[#101828]">Add or import your catalogue</h2>
            <p className="text-sm text-[#526071]">
              Start with the built-in 50-product fictional electrical catalogue, or import your own Excel/CSV sheet inside the workspace.
            </p>
            <div className="grid sm:grid-cols-2 gap-3 text-xs">
              <button
                type="button"
                onClick={() => setCatChoice("sample")}
                className={`p-4 rounded-xl border text-left grid gap-1 ${
                  catChoice === "sample" ? "border-[#245BFF] bg-[#EEF3FF]" : "border-[#E2E6EC]"
                }`}
              >
                <b className="text-sm text-[#101828]">Use 50 sample products</b>
                <span className="text-[#526071]">Explore order matching and booklets right away.</span>
              </button>
              <button
                type="button"
                onClick={() => setCatChoice("import")}
                className={`p-4 rounded-xl border text-left grid gap-1 ${
                  catChoice === "import" ? "border-[#245BFF] bg-[#EEF3FF]" : "border-[#E2E6EC]"
                }`}
              >
                <b className="text-sm text-[#101828]">Import Excel / CSV next</b>
                <span className="text-[#526071]">Map your SKUs, units, and rates in Catalogue.</span>
              </button>
            </div>
            <div className="flex justify-between">
              <Button type="button" variant="outline" onClick={() => setStep(1)}>Back</Button>
              <Button type="button" onClick={() => setStep(3)}>Continue <ArrowRight size={15} /></Button>
            </div>
          </div>
        )}

        {step === 3 && (
          <div className="grid gap-4">
            <h2 className="text-xl font-bold text-[#101828]">Try a sample customer order</h2>
            <p className="text-sm text-[#526071]">
              Here is how OrderPilot extracts quantities and highlights missing details before approval:
            </p>
            <div className="bg-[#F7F8FA] border border-[#E2E6EC] rounded-xl p-4 text-xs grid gap-2">
              <div className="text-[#526071] font-semibold">SAMPLE MESSAGE</div>
              <div>&ldquo;Bhai Havells 1.5 red wire 10 coil, 32A DP MCB 15 pcs bhej dena.&rdquo;</div>
              <div className="grid sm:grid-cols-2 gap-2 pt-1">
                <div className="bg-white border border-[#E2E6EC] rounded-lg px-3 py-2 flex justify-between">
                  <span>Havells 1.5 Red Wire</span>
                  <span className="text-[#087A55] font-medium">10 coil · Matched</span>
                </div>
                <div className="bg-white border border-[#E2E6EC] rounded-lg px-3 py-2 flex justify-between">
                  <span>32A DP MCB</span>
                  <span className="text-[#A85B00] font-medium">15 pcs · Choose brand</span>
                </div>
              </div>
            </div>
            <div className="flex justify-between">
              <Button type="button" variant="outline" onClick={() => setStep(2)}>Back</Button>
              <Button type="button" onClick={() => setStep(4)}>Continue <ArrowRight size={15} /></Button>
            </div>
          </div>
        )}

        {step === 4 && (
          <div className="grid gap-4">
            <div className="flex items-center gap-2 text-[#087A55] font-semibold">
              <CheckCircle2 size={20} /> Ready to review your first order
            </div>
            <p className="text-sm text-[#526071]">
              Business: <b>{bizName}</b> · Type: <b>{industry}</b> · Catalogue:{" "}
              <b>{catChoice === "sample" ? "50 sample products" : "Ready for Excel/CSV import"}</b>
            </p>
            <div className="flex justify-between">
              <Button type="button" variant="outline" onClick={() => setStep(3)}>Back</Button>
              <Button type="button" disabled={saving} onClick={finishOnboarding}>
                {saving ? "Saving…" : "Save & Open Workspace"} <ArrowRight size={15} />
              </Button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
