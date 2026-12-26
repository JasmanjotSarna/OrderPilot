"use client";
import { useState } from "react";
import { ArrowRight, Send, X } from "lucide-react";
import { PilotAvatar, type PilotState } from "./brand";
import { Button } from "./ui/button";

export type PilotAction = {
  label: string;
  type: string;
  page?: number;
  filter?: string;
  brand?: string;
  order_id?: number;
  walkthrough?: {
    id: string;
    title: string;
    steps: { page: number; text: string }[];
  };
};

type Message = {
  role: "user" | "pilot";
  text: string;
  actions?: PilotAction[];
};

export function PilotPanel({
  open,
  onClose,
  page,
  orderId,
  request,
  onAction,
}: {
  open: boolean;
  onClose: () => void;
  page: number;
  orderId?: number;
  request: (path: string, body?: unknown) => Promise<any>;
  onAction: (action: PilotAction) => void;
}) {
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [pilotState, setPilotState] = useState<PilotState>("idle");
  const [lastIntent, setLastIntent] = useState<string | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);

  if (!open) return null;

  async function ask(q: string) {
    const trimmed = q.trim();
    if (!trimmed) return;
    setInput("");
    setMessages((m) => [...m, { role: "user", text: trimmed }]);
    setBusy(true);
    setPilotState("processing");
    try {
      const res = await request("/pilot/ask", {
        query: trimmed,
        page,
        order_id: orderId || null,
        last_intent: lastIntent,
      });
      setLastIntent(res.intent || null);
      setPilotState(res.walkthrough ? "guiding" : "presenting");
      setMessages((m) => [
        ...m,
        { role: "pilot", text: res.answer, actions: res.actions || [] },
      ]);
    } catch (e) {
      setPilotState("error");
      setMessages((m) => [
        ...m,
        { role: "pilot", text: (e as Error).message || "Could not reach Pilot right now." },
      ]);
    } finally {
      setBusy(false);
    }
  }

  const chips = [
    ...(orderId ? ["Check this order", "Why can't I approve this order?"] : []),
    ...(page === 2 ? ["Products without prices", "How do I import my catalogue?"] : []),
    ...(page === 9 ? ["How do I create a quotation?", "Show pending orders"] : []),
    ...(page === 10 ? ["Open Booklet Studio", "Products without prices"] : []),
    ...(page !== 2 && page !== 9 && page !== 10 && !orderId
      ? ["Show pending orders", "Products without prices", "How do I import my catalogue?"]
      : []),
  ];

  return (
    <aside
      aria-label="Pilot Assistant"
      className="!left-auto !right-0 !w-full sm:!w-96 !bg-white !text-slate-900 border-l border-slate-200 shadow-xl !z-40 flex flex-col justify-between p-4"
    >
      <div className="grid gap-3 overflow-y-auto">
        <div className="flex items-center justify-between border-b border-slate-200 pb-3">
          <div className="flex items-center gap-2.5">
            <PilotAvatar state={input.trim() ? "listening" : pilotState} size={28} />
            <div>
              <div className="font-semibold text-sm">Pilot</div>
              <div className="text-xs text-slate-500">
                {orderId ? `Reviewing OP-${String(orderId).padStart(4, "0")}` : "Workspace assistant · Rule-based"}
              </div>
            </div>
          </div>
          <button type="button" onClick={onClose} aria-label="Close Pilot" className="text-slate-400 hover:text-slate-700">
            <X size={18} />
          </button>
        </div>

        <div className="flex flex-wrap gap-1.5">
          {chips.map((c) => (
            <button
              key={c}
              type="button"
              onClick={() => ask(c)}
              className="text-xs px-2.5 py-1 rounded-md border border-slate-200 hover:border-blue-400 hover:bg-slate-50 text-slate-700"
            >
              {c}
            </button>
          ))}
        </div>

        <div className="grid gap-3 mt-1">
          {messages.length === 0 && (
            <p className="text-xs text-slate-500 leading-relaxed">
              Ask in English, Hindi, or Hinglish—for example: &ldquo;Aaj kitne order aaye?&rdquo;,
              &ldquo;Products without prices&rdquo;, or &ldquo;How do I import my catalogue?&rdquo;.
              Pilot reads verified database records and never approves or deletes data on its own.
            </p>
          )}
          {messages.map((m, idx) => (
            <div
              key={idx}
              className={`rounded-lg px-3 py-2 text-sm grid gap-2 ${
                m.role === "user"
                  ? "bg-blue-600 text-white ml-8"
                  : "bg-slate-100 text-slate-800 mr-4"
              }`}
            >
              <span>{m.text}</span>
              {m.actions && m.actions.length > 0 && (
                <div className="flex flex-wrap gap-1.5 pt-1">
                  {m.actions.map((a, j) => (
                    <button
                      key={j}
                      type="button"
                      onClick={() => onAction(a)}
                      className="text-xs px-2 py-1 rounded bg-white border border-slate-200 text-blue-700 hover:border-blue-400 inline-flex items-center gap-1"
                    >
                      {a.label} <ArrowRight size={12} />
                    </button>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>
      </div>

      <form
        className="flex gap-2 pt-3 border-t border-slate-200 mt-3"
        onSubmit={(e) => {
          e.preventDefault();
          ask(input);
        }}
      >
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask Pilot…"
          className="flex-1 text-sm"
          disabled={busy}
        />
        <Button type="submit" disabled={busy || !input.trim()}>
          <Send size={14} />
        </Button>
      </form>
    </aside>
  );
}
