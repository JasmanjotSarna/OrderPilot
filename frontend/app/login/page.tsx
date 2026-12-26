"use client";
import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Eye, EyeOff } from "lucide-react";
import { AuthSplitLayout } from "../../components/auth-split";
import { Button } from "../../components/ui/button";

const api = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPw, setShowPw] = useState(false);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const [forgotMsg, setForgotMsg] = useState("");
  const [workspaces, setWorkspaces] = useState<{ id: number; name: string; role: string }[]>([]);
  const [token, setToken] = useState("");

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setErr("");
    setBusy(true);
    try {
      const r = await fetch(`${api}/auth/workspaces`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password }),
      });
      if (!r.ok) {
        const d = await r.json().catch(() => ({}));
        throw Error(typeof d.detail === "string" ? d.detail : "Sign in failed");
      }
      const data = await r.json();
      if (data.mode === "local") {
        router.push("/app");
        return;
      }
      if (data.workspaces.length === 0) {
        sessionStorage.setItem("op_token", data.token);
        router.push("/onboarding");
        return;
      }
      if (data.workspaces.length === 1) {
        sessionStorage.setItem("op_token", data.token);
        sessionStorage.setItem("op_bid", String(data.workspaces[0].id));
        router.push("/app");
        return;
      }
      setToken(data.token);
      setWorkspaces(data.workspaces);
    } catch (ex) {
      setErr((ex as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <AuthSplitLayout>
      {workspaces.length > 0 ? (
          <div className="grid gap-3">
            <h1 className="text-xl font-bold text-slate-900">Select a workspace</h1>
            {workspaces.map((w) => (
              <button
                key={w.id}
                type="button"
                className="border border-slate-200 rounded-lg px-4 py-3 text-left hover:border-blue-500 flex justify-between items-center"
                onClick={() => {
                  sessionStorage.setItem("op_token", token);
                  sessionStorage.setItem("op_bid", String(w.id));
                  router.push("/app");
                }}
              >
                <span className="font-medium text-slate-900">{w.name}</span>
                <span className="text-xs text-slate-500">{w.role}</span>
              </button>
            ))}
          </div>
        ) : (
          <>
            <div>
              <h1 className="text-2xl font-bold text-[#101828]">Welcome back.</h1>
              <p className="text-sm text-[#526071] mt-1">Let&apos;s get your orders moving.</p>
            </div>
            {err && <div role="alert" className="text-sm text-red-700 bg-red-50 border border-red-200 rounded-lg px-3 py-2">{err}</div>}
            {forgotMsg && <div className="text-xs text-blue-800 bg-blue-50 border border-blue-200 rounded-lg px-3 py-2">{forgotMsg}</div>}
            <form className="grid gap-4" onSubmit={onSubmit}>
              <label>
                Work email
                <input
                  type="email"
                  name="email"
                  autoComplete="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="rajesh@sarnaelectricals.in"
                />
              </label>
              <label>
                <div className="flex items-center justify-between">
                  <span>Password</span>
                  <button
                    type="button"
                    className="text-xs font-normal text-blue-600 hover:underline"
                    onClick={() =>
                      setForgotMsg(
                        "Password reset requires hosted Supabase email configuration. In local demo mode, click Open local demo workspace below.",
                      )
                    }
                  >
                    Forgot password?
                  </button>
                </div>
                <div className="relative flex items-center">
                  <input
                    type={showPw ? "text" : "password"}
                    name="password"
                    autoComplete="current-password"
                    required
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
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
              <Button type="submit" disabled={busy}>{busy ? "Signing in…" : "Sign in"}</Button>
            </form>
            <div className="border-t border-slate-200 pt-4 flex flex-wrap justify-between gap-2 text-xs text-slate-600">
              <Link href="/signup" className="text-blue-600 hover:underline">Create an account</Link>
              <Link href="/app" className="text-blue-600 hover:underline">Open local demo workspace</Link>
            </div>
          </>
        )}
    </AuthSplitLayout>
  );
}
