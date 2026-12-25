"use client";
import { useEffect, useState } from "react";
import { Check, Copy, MessageSquare, Search, X } from "lucide-react";
import { Button } from "./ui/button";

export function CommandPalette({
  open,
  onClose,
  onNavigate,
  onOpenOrder,
  request,
}: {
  open: boolean;
  onClose: () => void;
  onNavigate: (page: number, filter?: string) => void;
  onOpenOrder: (id: number) => void;
  request: (path: string) => Promise<any>;
}) {
  const [q, setQ] = useState("");
  const [orders, setOrders] = useState<{ id: number; customer: string | null; status: string }[]>([]);
  const [products, setProducts] = useState<{ id: number; name: string; sku: string }[]>([]);

  useEffect(() => {
    if (!open || !q.trim()) {
      return;
    }
    const timer = setTimeout(() => {
      request("/orders?size=5&q=" + encodeURIComponent(q))
        .then((r) => setOrders(r.items || []))
        .catch(() => {});
      request("/products?size=5&q=" + encodeURIComponent(q))
        .then((r) => setProducts(r.items || []))
        .catch(() => {});
    }, 150);
    return () => clearTimeout(timer);
  }, [open, q, request]);

  if (!open) return null;
  const quick = [
    { label: "Overview (Dashboard)", action: () => onNavigate(0) },
    { label: "New Order", action: () => onNavigate(1) },
    { label: "Needs Review Inbox", action: () => onNavigate(3, "Pending") },
    { label: "All Orders", action: () => onNavigate(3, "") },
    { label: "Customers", action: () => onNavigate(6) },
    { label: "Product Catalogue", action: () => onNavigate(2) },
    { label: "Analytics & Health", action: () => onNavigate(7) },
    { label: "Onboarding Checklist", action: () => onNavigate(8) },
    { label: "Settings", action: () => onNavigate(4) },
  ].filter((x) => !q.trim() || x.label.toLowerCase().includes(q.toLowerCase()));

  return (
    <div
      className="fixed inset-0 z-50 bg-slate-950/50 flex items-start justify-center pt-20 px-4"
      onClick={onClose}
    >
      <div
        className="w-full max-w-xl rounded-xl border border-slate-200 bg-white p-4 shadow-2xl grid gap-3"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center gap-2 border-b border-slate-200 pb-2">
          <Search size={18} className="text-slate-400" />
          <input
            autoFocus
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Jump to page, search OP-0001, customer, or SKU…"
            className="w-full border-0 outline-none text-sm"
          />
          <button type="button" onClick={onClose} aria-label="Close search">
            <X size={16} />
          </button>
        </div>
        <div className="max-h-80 overflow-y-auto grid gap-2 text-sm">
          {quick.length > 0 && <b className="text-xs text-slate-500">NAVIGATION</b>}
          {quick.map((item) => (
            <button
              key={item.label}
              type="button"
              className="text-left px-3 py-2 rounded-lg hover:bg-slate-100"
              onClick={() => {
                item.action();
                onClose();
              }}
            >
              {item.label}
            </button>
          ))}
          {q.trim() && orders.length > 0 && (
            <>
              <b className="text-xs text-slate-500 mt-1">ORDERS</b>
              {orders.map((o) => (
                <button
                  key={o.id}
                  type="button"
                  className="text-left px-3 py-2 rounded-lg hover:bg-slate-100 flex justify-between"
                  onClick={() => {
                    onOpenOrder(o.id);
                    onClose();
                  }}
                >
                  <span>OP-{String(o.id).padStart(4, "0")} · {o.customer || "Walk-in"}</span>
                  <span className="text-xs text-slate-500">{o.status}</span>
                </button>
              ))}
            </>
          )}
          {q.trim() && products.length > 0 && (
            <>
              <b className="text-xs text-slate-500 mt-1">PRODUCTS</b>
              {products.map((p) => (
                <button
                  key={p.id}
                  type="button"
                  className="text-left px-3 py-2 rounded-lg hover:bg-slate-100 flex justify-between"
                  onClick={() => {
                    onNavigate(2);
                    onClose();
                  }}
                >
                  <span>{p.name}</span>
                  <span className="text-xs text-slate-500">{p.sku}</span>
                </button>
              ))}
            </>
          )}
        </div>
      </div>
    </div>
  );
}

export function ClarificationPanel({
  orderId,
  request,
}: {
  orderId: number;
  request: (path: string, body?: unknown) => Promise<any>;
}) {
  const [lang, setLang] = useState<"hinglish" | "hindi" | "english">("hinglish");
  const [tone, setTone] = useState<"friendly" | "professional">("friendly");
  const [msg, setMsg] = useState("");
  const [copied, setCopied] = useState(false);
  const [busy, setBusy] = useState(false);

  async function generate() {
    setBusy(true);
    try {
      const r = await request(`/orders/${orderId}/clarification`, {
        language: lang,
        tone,
      });
      setMsg(r.message || "");
      setCopied(false);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="grid gap-3">
      <div className="bar">
        <b className="flex items-center gap-2">
          <MessageSquare size={16} className="text-slate-600" />
          Customer Clarification Message
        </b>
        <div className="flex gap-2">
          <select
            aria-label="Clarification language"
            value={lang}
            onChange={(e) => setLang(e.target.value as "hinglish" | "hindi" | "english")}
          >
            <option value="hinglish">Hinglish</option>
            <option value="hindi">Hindi</option>
            <option value="english">English</option>
          </select>
          <select
            aria-label="Clarification tone"
            value={tone}
            onChange={(e) => setTone(e.target.value as "friendly" | "professional")}
          >
            <option value="friendly">Friendly</option>
            <option value="professional">Professional</option>
          </select>
          <Button type="button" variant="outline" disabled={busy} onClick={generate}>
            Generate message
          </Button>
        </div>
      </div>
      {msg && (
        <div className="grid gap-2">
          <textarea
            rows={4}
            value={msg}
            onChange={(e) => setMsg(e.target.value)}
          />
          <div className="flex justify-end">
            <Button
              type="button"
              variant="outline"
              onClick={() => {
                navigator.clipboard?.writeText(msg);
                setCopied(true);
              }}
            >
              {copied ? <Check size={16} /> : <Copy size={16} />}
              {copied ? "Copied" : "Copy for WhatsApp"}
            </Button>
          </div>
        </div>
      )}
    </section>
  );
}

export function ShortcutHelpModal({
  open,
  onClose,
}: {
  open: boolean;
  onClose: () => void;
}) {
  if (!open) return null;
  const rows = [
    ["Ctrl + K", "Open global command search"],
    ["Alt + ↑ / ↓", "Move between order review line items"],
    ["Ctrl + V (New Order)", "Paste WhatsApp screenshot from clipboard"],
    ["?", "Toggle keyboard shortcuts help"],
    ["Esc", "Close open dialog"],
  ];
  return (
    <div
      className="fixed inset-0 z-50 bg-slate-950/50 flex items-center justify-center px-4"
      onClick={onClose}
    >
      <div
        className="w-full max-w-md rounded-xl border border-slate-200 bg-white p-5 shadow-2xl grid gap-3"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="bar">
          <b>Keyboard Shortcuts</b>
          <button type="button" onClick={onClose} aria-label="Close shortcuts">
            <X size={16} />
          </button>
        </div>
        <div className="grid gap-2 text-sm">
          {rows.map(([k, d]) => (
            <div key={k} className="flex justify-between border-b border-slate-100 pb-2">
              <kbd className="px-2 py-0.5 bg-slate-100 rounded text-xs font-mono">{k}</kbd>
              <span className="text-slate-600">{d}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

export function OnboardingChecklist({
  profileConfigured,
  totalProducts,
  healthyCatalogue,
  totalOrders,
  approvedOrders,
  exportsTotal,
  customerCount,
  onNavigate,
}: {
  profileConfigured: boolean;
  totalProducts: number;
  healthyCatalogue: boolean;
  totalOrders: number;
  approvedOrders: number;
  exportsTotal: number;
  customerCount: number;
  onNavigate: (page: number) => void;
}) {
  const steps = [
    { label: "1. Configure business profile & industry", done: profileConfigured, page: 4 },
    { label: "2. Import product catalogue (CSV / XLSX)", done: totalProducts > 0, page: 2 },
    { label: "3. Verify catalogue units & prices", done: totalProducts > 0 && healthyCatalogue, page: 7 },
    { label: "4. Register or select a customer", done: customerCount > 0, page: 6 },
    { label: "5. Process first Hinglish or document order", done: totalOrders > 0, page: 1 },
    { label: "6. Review and approve an order", done: approvedOrders > 0, page: 3 },
    { label: "7. Download Excel, Tally XML, or Confirmation PDF", done: exportsTotal > 0, page: 3 },
  ];
  const completed = steps.filter((s) => s.done).length;
  return (
    <section className="grid gap-4">
      <div className="bar">
        <div>
          <h2>Guided Onboarding Checklist</h2>
          <p>{completed} of {steps.length} milestones completed in this workspace</p>
        </div>
      </div>
      <div className="grid gap-2">
        {steps.map((s) => (
          <div
            key={s.label}
            className="flex items-center justify-between border border-slate-200 rounded-lg px-4 py-3"
          >
            <span className={s.done ? "text-emerald-700 font-medium" : "text-slate-700"}>
              {s.done ? "✓ " : "○ "}
              {s.label}
            </span>
            <Button type="button" variant="outline" onClick={() => onNavigate(s.page)}>
              Open
            </Button>
          </div>
        ))}
      </div>
    </section>
  );
}
