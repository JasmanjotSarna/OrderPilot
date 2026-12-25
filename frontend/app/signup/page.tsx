"use client";
import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { AuthSplitLayout } from "../../components/auth-split";
import { Button } from "../../components/ui/button";

export default function SignupPage() {
  const router = useRouter();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [pw, setPw] = useState("");
  const [confirmPw, setConfirmPw] = useState("");
  const [agreed, setAgreed] = useState(false);
  const [err, setErr] = useState("");

  function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (pw !== confirmPw) {
      setErr("Passwords do not match.");
      return;
    }
    if (!agreed) {
      setErr("Please acknowledge the Terms of Service and Privacy Policy.");
      return;
    }
    sessionStorage.setItem("op_onboard_name", name);
    sessionStorage.setItem("op_onboard_email", email);
    router.push("/onboarding");
  }

  return (
    <AuthSplitLayout>
      <div>
        <h1 className="text-2xl font-bold text-slate-950">Let&apos;s get your business moving.</h1>
        <p className="text-sm text-slate-600 mt-1">Create your workspace and process your first order.</p>
      </div>
      {err && <div role="alert" className="text-sm text-red-700 bg-red-50 border border-red-200 rounded-lg px-3 py-2">{err}</div>}
      <form className="grid gap-4" onSubmit={onSubmit}>
        <label>Full name<input name="name" autoComplete="name" required value={name} onChange={(e) => setName(e.target.value)} placeholder="Rajesh Gupta" /></label>
          <label>Work email<input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} placeholder="rajesh@guptaelectricals.in" /></label>
          <label>Password<input type="password" required minLength={8} value={pw} onChange={(e) => setPw(e.target.value)} /></label>
          <label>Confirm password<input type="password" required minLength={8} value={confirmPw} onChange={(e) => setConfirmPw(e.target.value)} /></label>
          <label className="flex items-center gap-2 text-xs text-slate-600">
            <input type="checkbox" className="!w-auto" checked={agreed} onChange={(e) => setAgreed(e.target.checked)} />
            <span>I accept the <Link href="/terms" className="text-blue-600 underline">Terms</Link> and <Link href="/privacy" className="text-blue-600 underline">Privacy Policy</Link>.</span>
          </label>
          <Button type="submit">Continue to onboarding</Button>
        </form>
      <div className="border-t border-slate-200 pt-4 text-xs text-slate-600 flex justify-between">
        <Link href="/login" className="text-blue-600 hover:underline">Already have an account? Sign in</Link>
        <Link href="/app" className="text-blue-600 hover:underline">Try demo</Link>
      </div>
    </AuthSplitLayout>
  );
}
