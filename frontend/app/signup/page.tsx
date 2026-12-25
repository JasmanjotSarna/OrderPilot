"use client";
import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Eye, EyeOff } from "lucide-react";
import { AuthSplitLayout } from "../../components/auth-split";
import { Button } from "../../components/ui/button";

const api = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

export default function SignupPage() {
  const router = useRouter();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [pw, setPw] = useState("");
  const [confirmPw, setConfirmPw] = useState("");
  const [showPw, setShowPw] = useState(false);
  const [agreed, setAgreed] = useState(false);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");
  const [err, setErr] = useState("");

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setErr("");
    setNotice("");
    if (pw !== confirmPw) {
      setErr("Passwords do not match.");
      return;
    }
    if (!agreed) {
      setErr("Please acknowledge the Terms of Service and Privacy Policy.");
      return;
    }
    setBusy(true);
    try {
      const r = await fetch(`${api}/auth/register`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ full_name: name.trim(), email: email.trim(), password: pw }),
      });
      const data = await r.json().catch(() => ({}));
      if (!r.ok) {
        throw Error(typeof data.detail === "string" ? data.detail : "Could not create account.");
      }
      if (data.email_verification_required) {
        setNotice(data.message || "Check your email to verify your account before signing in.");
        return;
      }
      if (data.token && data.mode !== "local") {
        sessionStorage.setItem("op_token", data.token);
      }
      if (data.business_id) {
        sessionStorage.setItem("op_bid", String(data.business_id));
      }
      sessionStorage.setItem("op_onboard_name", name.trim());
      router.push("/onboarding");
    } catch (ex) {
      setErr((ex as Error).message || "Could not reach the server. Please try again.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <AuthSplitLayout>
      <div>
        <h1 className="text-2xl font-bold text-[#101828]">Your first organised order starts here.</h1>
        <p className="text-sm text-[#526071] mt-1">Create your workspace and try a sample order.</p>
      </div>
      {err && <div role="alert" className="text-sm text-[#C73535] bg-red-50 border border-red-200 rounded-lg px-3 py-2">{err}</div>}
      {notice && <div role="status" className="text-sm text-[#087A55] bg-emerald-50 border border-emerald-200 rounded-lg px-3 py-2">{notice}</div>}
      <form className="grid gap-4" onSubmit={onSubmit}>
        <label>
          Full name
          <input name="name" autoComplete="name" required value={name} onChange={(e) => setName(e.target.value)} placeholder="Rajesh Gupta" />
        </label>
        <label>
          Work email
          <input type="email" name="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} placeholder="rajesh@guptaelectricals.in" />
        </label>
        <label>
          Password
          <div className="relative flex items-center">
            <input
              type={showPw ? "text" : "password"}
              name="new-password"
              autoComplete="new-password"
              required
              minLength={8}
              value={pw}
              onChange={(e) => setPw(e.target.value)}
              className="pr-10"
            />
            <button
              type="button"
              aria-label={showPw ? "Hide password" : "Show password"}
              className="absolute right-3 text-slate-400 hover:text-slate-700"
              onClick={() => setShowPw(!showPw)}
            >
              {showPw ? <EyeOff size={16} /> : <Eye size={16} />}
            </button>
          </div>
        </label>
        <label>
          Confirm password
          <input type={showPw ? "text" : "password"} autoComplete="new-password" required minLength={8} value={confirmPw} onChange={(e) => setConfirmPw(e.target.value)} />
        </label>
        <label className="flex items-center gap-2 text-xs text-[#526071]">
          <input type="checkbox" className="!w-auto" checked={agreed} onChange={(e) => setAgreed(e.target.checked)} />
          <span>I accept the <Link href="/terms" className="text-[#245BFF] underline">Terms</Link> and <Link href="/privacy" className="text-[#245BFF] underline">Privacy Policy</Link>.</span>
        </label>
        <Button type="submit" disabled={busy}>{busy ? "Creating account…" : "Continue to onboarding"}</Button>
      </form>
      <div className="border-t border-[#E2E6EC] pt-4 text-xs text-[#526071] flex justify-between">
        <Link href="/login" className="text-[#245BFF] hover:underline">Already have an account? Sign in</Link>
        <Link href="/app" className="text-[#245BFF] hover:underline">Explore local demo</Link>
      </div>
    </AuthSplitLayout>
  );
}
