"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowRight, Minus, Send, X } from "lucide-react";
import { PilotAvatar, type PilotState } from "./brand";

const api = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

function localPublicFallback(query: string): {
  answer: string;
  actions: { label: string; href: string }[];
} {
  const q = query.toLowerCase();
  if (q.includes("excel") || q.includes("csv") || q.includes("catalogue")) {
    return {
      answer:
        "Yes. Import your existing Excel (.xlsx) or CSV catalogue with column mapping, duplicate detection, and Catalogue Health checks.",
      actions: [{ label: "Try Interactive Demo", href: "/demo" }],
    };
  }
  if (q.includes("hindi") || q.includes("hinglish")) {
    return {
      answer:
        "OrderPilot parses informal Hindi/Hinglish orders (coil, bundle, dabbe, peti) and drafts customer clarifications in Hindi, Hinglish, or English.",
      actions: [{ label: "Watch Order Flow", href: "/#story" }],
    };
  }
  if (q.includes("price") || q.includes("cost") || q.includes("plan")) {
    return {
      answer:
        "Proposed plans start with a limited Free Trial (₹0), Starter (₹999/mo), Growth (₹2,499/mo), and Professional (₹4,999/mo). Billing is inactive during local pilot.",
      actions: [{ label: "View Pricing", href: "/pricing" }],
    };
  }
  return {
    answer:
      "OrderPilot converts WhatsApp messages, handwritten slips, PDFs, and Excel sheets into verified sales orders, quotations, and product booklets.",
    actions: [{ label: "Try Interactive Demo", href: "/demo" }],
  };
}

export function PublicPilotWidget() {
  const [open, setOpen] = useState(false);
  const [dismissed, setDismissed] = useState(false);
  const [input, setInput] = useState("");
  const [state, setState] = useState<PilotState>("idle");
  const [messages, setMessages] = useState<
    { role: "user" | "pilot"; text: string; actions?: { label: string; href: string }[] }[]
  >([]);

  useEffect(() => {
    try {
      if (localStorage.getItem("op_public_pilot_dismissed") === "1") {
        const t = setTimeout(() => setDismissed(true), 0);
        return () => clearTimeout(t);
      }
    } catch {}
    return;
  }, []);

  async function ask(q: string) {
    const trimmed = q.trim();
    if (!trimmed) return;
    setInput("");
    setMessages((m) => [...m, { role: "user", text: trimmed }]);
    setState("processing");
    try {
      const r = await fetch(`${api}/pilot/public`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query: trimmed }),
      });
      if (!r.ok) throw new Error("Fallback");
      const data = await r.json();
      setState("presenting");
      setMessages((m) => [
        ...m,
        { role: "pilot", text: data.answer, actions: data.actions || [] },
      ]);
    } catch {
      const fb = localPublicFallback(trimmed);
      setState("presenting");
      setMessages((m) => [...m, { role: "pilot", text: fb.answer, actions: fb.actions }]);
    }
  }

  if (dismissed && !open) return null;

  return (
    <div className="fixed bottom-4 right-4 z-40">
      {!open ? (
        <div className="flex items-center gap-1.5 bg-white border border-slate-200 rounded-full shadow-md pl-2 pr-2.5 py-1.5">
          <button
            type="button"
            onClick={() => setOpen(true)}
            className="flex items-center gap-2 text-xs font-medium text-slate-800 hover:text-blue-600 pr-1"
          >
            <PilotAvatar state="idle" size={24} />
            <span>Ask Pilot</span>
          </button>
          <button
            type="button"
            aria-label="Hide Pilot"
            onClick={() => {
              setDismissed(true);
              try {
                localStorage.setItem("op_public_pilot_dismissed", "1");
              } catch {}
            }}
            className="text-slate-400 hover:text-slate-700 p-0.5"
          >
            <X size={13} />
          </button>
        </div>
      ) : (
        <div
          role="dialog"
          aria-label="Pilot product assistant"
          className="w-[calc(100vw-2rem)] sm:w-96 bg-white border border-slate-200 rounded-2xl shadow-xl overflow-hidden flex flex-col max-h-[75vh]"
        >
          <div className="px-4 py-3 border-b border-slate-200 flex items-center justify-between bg-slate-50">
            <div className="flex items-center gap-2.5">
              <PilotAvatar state={input.trim() ? "listening" : state} size={26} />
              <div>
                <div className="text-sm font-semibold text-slate-900">Pilot</div>
                <div className="text-[11px] text-slate-500">Product guide · Curated knowledge base</div>
              </div>
            </div>
            <button
              type="button"
              aria-label="Minimize Pilot"
              onClick={() => setOpen(false)}
              className="text-slate-400 hover:text-slate-700 p-1"
            >
              <Minus size={16} />
            </button>
          </div>

          <div className="p-4 grid gap-3 overflow-y-auto text-xs">
            <div className="flex flex-wrap gap-1.5">
              {[
                "Can I use my Excel catalogue?",
                "Can it understand Hindi?",
                "How much does it cost?",
                "Can I create quotations?",
              ].map((chip) => (
                <button
                  key={chip}
                  type="button"
                  onClick={() => ask(chip)}
                  className="px-2.5 py-1 rounded-md border border-slate-200 hover:border-blue-400 text-slate-700 bg-white"
                >
                  {chip}
                </button>
              ))}
            </div>

            {messages.length === 0 && (
              <p className="text-slate-500 leading-relaxed">
                Ask about OrderPilot features, Excel catalogue import, Hindi/Hinglish parsing, quotations, or pricing.
              </p>
            )}

            {messages.map((m, idx) => (
              <div
                key={idx}
                className={`rounded-xl px-3 py-2.5 ${
                  m.role === "user"
                    ? "bg-blue-600 text-white ml-8"
                    : "bg-slate-50 border border-slate-200 text-slate-800 mr-4"
                }`}
              >
                <p className="leading-relaxed">{m.text}</p>
                {m.actions && m.actions.length > 0 && (
                  <div className="flex flex-wrap gap-1.5 mt-2">
                    {m.actions.map((a) => (
                      <Link
                        key={a.label}
                        href={a.href}
                        className="inline-flex items-center gap-1 bg-white border border-slate-200 hover:border-blue-400 rounded-md px-2 py-1 text-[11px] font-medium text-blue-700"
                      >
                        {a.label} <ArrowRight size={11} />
                      </Link>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>

          <form
            className="p-3 border-t border-slate-200 flex gap-2 bg-white"
            onSubmit={(e) => {
              e.preventDefault();
              ask(input);
            }}
          >
            <input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask about OrderPilot…"
              className="flex-1 text-xs border border-slate-200 rounded-lg px-3 py-2"
            />
            <button
              type="submit"
              aria-label="Send question"
              className="px-3 py-2 rounded-lg bg-blue-600 text-white hover:bg-blue-700 inline-flex items-center"
            >
              <Send size={14} />
            </button>
          </form>
        </div>
      )}
    </div>
  );
}
