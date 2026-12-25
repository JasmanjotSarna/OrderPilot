"use client";
import { useEffect, useState } from "react";
import { ArrowRight, CheckCircle2, Copy, Download, FileText, GitBranch, Plus, Trash2 } from "lucide-react";
import { Button } from "./ui/button";

type QLine = {
  kind: "item" | "heading";
  product_id: number | null;
  sku?: string | null;
  name: string;
  brand?: string | null;
  unit?: string | null;
  quantity: number | null;
  unit_price: number | null;
  discount_pct: number;
  discount_fixed: number;
  tax_rate: number;
  optional: boolean;
  line_total?: number | null;
};

type Quotation = {
  id: number;
  number: string;
  status: string;
  subject: string | null;
  enquiry_ref?: string | null;
  valid_until: string | null;
  tax_inclusive?: boolean;
  charges?: {
    doc_discount_pct?: number;
    doc_discount_fixed?: number;
    freight?: number;
    packing?: number;
    insurance?: number;
    other_charges?: number;
  };
  notes?: string | null;
  terms?: string | null;
  customer_snapshot: { name?: string };
  lines: QLine[];
  totals: { subtotal?: number; doc_discount?: number; charges?: number; tax_total?: number; grand_total?: number; amount_in_words?: string };
  converted_order_id: number | null;
  version: number;
  created: string;
};

const inr = (n?: number | null) =>
  n == null ? "—" : "₹" + Number(n).toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

export function QuotationsView({
  api,
  headers,
  owner,
  request,
  onOpenOrder,
}: {
  api: string;
  headers: Record<string, string>;
  owner: boolean;
  request: (path: string, body?: unknown, method?: string) => Promise<any>;
  onOpenOrder: (id: number) => void;
}) {
  const [list, setList] = useState<Quotation[]>([]);
  const [active, setActive] = useState<Quotation | null>(null);
  const [enqCustomer, setEnqCustomer] = useState("");
  const [enqRaw, setEnqRaw] = useState("");
  const [template, setTemplate] = useState<"executive" | "modern" | "compact_trade" | "showcase">("executive");
  const [margin, setMargin] = useState<any>(null);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const [copied, setCopied] = useState(false);

  async function refresh() {
    try {
      setList(await request("/quotations"));
    } catch (e) {
      setErr((e as Error).message);
    }
  }

  useEffect(() => {
    request("/quotations")
      .then(setList)
      .catch((e) => setErr((e as Error).message));
  }, [request]);

  async function openQuote(id: number) {
    setErr("");
    setMargin(null);
    const q = await request(`/quotations/${id}`);
    setActive(q);
    if (owner) {
      request(`/quotations/${id}/margin`).then(setMargin).catch(() => {});
    }
  }

  async function createFromEnquiry(e: React.FormEvent) {
    e.preventDefault();
    if (!enqRaw.trim()) return;
    setBusy(true);
    setErr("");
    try {
      const q = await request("/quotations/from-enquiry", {
        customer_name: enqCustomer.trim() || null,
        raw: enqRaw,
      });
      setEnqCustomer("");
      setEnqRaw("");
      await refresh();
      await openQuote(q.id);
    } catch (ex) {
      setErr((ex as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function downloadPdf() {
    if (!active) return;
    const r = await fetch(`${api}/quotations/${active.id}/pdf?template=${template}`, {
      method: "POST",
      headers: { ...headers },
    });
    if (!r.ok) {
      setErr("Could not generate PDF");
      return;
    }
    const blob = await r.blob();
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `${active.number}-${template}.pdf`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 30000);
  }

  async function saveDraft() {
    if (!active) return;
    setBusy(true);
    setErr("");
    try {
      const updated = await request(
        `/quotations/${active.id}`,
        {
          subject: active.subject,
          enquiry_ref: active.enquiry_ref ?? null,
          valid_until: active.valid_until,
          tax_inclusive: Boolean(active.tax_inclusive),
          doc_discount_pct: active.charges?.doc_discount_pct ?? 0,
          doc_discount_fixed: active.charges?.doc_discount_fixed ?? 0,
          freight: active.charges?.freight ?? 0,
          packing: active.charges?.packing ?? 0,
          insurance: active.charges?.insurance ?? 0,
          other_charges: active.charges?.other_charges ?? 0,
          notes: active.notes ?? null,
          terms: active.terms ?? null,
          version: active.version,
          lines: active.lines.map((l) => ({
            kind: l.kind || "item",
            product_id: l.product_id ?? null,
            sku: l.sku ?? null,
            name: l.name,
            brand: l.brand ?? null,
            unit: l.unit ?? null,
            quantity: l.quantity,
            unit_price: l.unit_price,
            discount_pct: l.discount_pct || 0,
            discount_fixed: l.discount_fixed || 0,
            tax_rate: l.tax_rate || 0,
            optional: Boolean(l.optional),
          })),
        },
        "PUT",
      );
      setActive(updated);
      await refresh();
      if (owner) request(`/quotations/${updated.id}/margin`).then(setMargin).catch(() => {});
    } catch (ex) {
      setErr((ex as Error).message);
    } finally {
      setBusy(false);
    }
  }

  if (active) {
    const shareMsg = `Dear ${active.customer_snapshot?.name || "Sir/Ma'am"},\n\nPlease find attached our quotation ${active.number} for ${inr(active.totals?.grand_total)}.\n\nPlease let us know if you need any changes.`;
    return (
      <div className="grid gap-5">
        <div className="bar">
          <div className="flex items-center gap-3">
            <Button type="button" variant="outline" onClick={() => setActive(null)}>
              All Quotations
            </Button>
            <h2>{active.number} · {active.status}</h2>
          </div>
          <div className="flex gap-2 flex-wrap">
            <select value={template} onChange={(e) => setTemplate(e.target.value as any)}>
              <option value="executive">Executive Template</option>
              <option value="modern">Modern Template</option>
              <option value="compact_trade">Compact Trade</option>
              <option value="showcase">Product Showcase</option>
            </select>
            <Button type="button" variant="outline" onClick={downloadPdf}>
              <Download size={15} /> Download PDF
            </Button>
            {active.status === "Draft" && (
              <Button type="button" disabled={busy} onClick={saveDraft}>
                Save Draft
              </Button>
            )}
            {active.status === "Draft" && (
              <Button
                type="button"
                variant="outline"
                onClick={async () => {
                  await saveDraft();
                  const q = await request(`/quotations/${active.id}/status?status=Finalized`, {});
                  setActive(q);
                  refresh();
                }}
              >
                <CheckCircle2 size={15} /> Finalize
              </Button>
            )}
            {active.status === "Finalized" && (
              <Button
                type="button"
                variant="outline"
                onClick={async () => {
                  const q = await request(`/quotations/${active.id}/status?status=Accepted`, {});
                  setActive(q);
                  refresh();
                }}
              >
                <CheckCircle2 size={15} /> Mark Accepted
              </Button>
            )}
            {active.status !== "Draft" && (
              <Button
                type="button"
                variant="outline"
                onClick={async () => {
                  const r = await request(`/quotations/${active.id}/revise`, {});
                  setActive(r);
                  refresh();
                }}
              >
                <GitBranch size={15} /> Create Revision
              </Button>
            )}
            {["Accepted", "Finalized", "Sent"].includes(active.status) && !active.converted_order_id && (
              <Button
                type="button"
                onClick={async () => {
                  const res = await request(`/quotations/${active.id}/convert`, {});
                  onOpenOrder(res.order_id);
                }}
              >
                Convert to Order <ArrowRight size={15} />
              </Button>
            )}
          </div>
        </div>
        {err && <p className="text-red-600 text-sm">{err}</p>}
        <div className="grid lg:grid-cols-[58%_1fr] gap-5 items-start">
          <section className="grid gap-3">
            <div className="grid md:grid-cols-2 gap-3">
              <label>
                Subject
                <input
                  disabled={active.status !== "Draft"}
                  value={active.subject || ""}
                  onChange={(e) => setActive({ ...active, subject: e.target.value })}
                />
              </label>
              <label>
                Valid Until
                <input
                  type="date"
                  disabled={active.status !== "Draft"}
                  value={(active.valid_until || "").slice(0, 10)}
                  onChange={(e) => setActive({ ...active, valid_until: e.target.value })}
                />
              </label>
            </div>
            <div className="grid md:grid-cols-3 gap-3">
              <label>
                Doc Discount %
                <input
                  type="number"
                  min="0"
                  max="100"
                  disabled={active.status !== "Draft"}
                  value={active.charges?.doc_discount_pct ?? 0}
                  onChange={(e) =>
                    setActive({
                      ...active,
                      charges: { ...active.charges, doc_discount_pct: +e.target.value || 0 },
                    })
                  }
                />
              </label>
              <label>
                Freight (₹)
                <input
                  type="number"
                  min="0"
                  disabled={active.status !== "Draft"}
                  value={active.charges?.freight ?? 0}
                  onChange={(e) =>
                    setActive({
                      ...active,
                      charges: { ...active.charges, freight: +e.target.value || 0 },
                    })
                  }
                />
              </label>
              <label>
                Terms &amp; Conditions
                <input
                  disabled={active.status !== "Draft"}
                  value={active.terms || ""}
                  onChange={(e) => setActive({ ...active, terms: e.target.value })}
                />
              </label>
            </div>
            <div className="grid gap-2">
              {active.lines.map((ln, idx) => (
                <div key={idx} className="border border-slate-200 rounded-lg p-3 grid md:grid-cols-[1fr_90px_80px_110px_80px_32px] gap-2 items-end text-sm">
                  <label>
                    Product
                    <input
                      disabled={active.status !== "Draft"}
                      value={ln.name}
                      onChange={(e) => {
                        const copy = [...active.lines];
                        copy[idx] = { ...ln, name: e.target.value };
                        setActive({ ...active, lines: copy });
                      }}
                    />
                  </label>
                  <label>
                    Qty
                    <input
                      type="number"
                      disabled={active.status !== "Draft"}
                      value={ln.quantity ?? ""}
                      onChange={(e) => {
                        const copy = [...active.lines];
                        copy[idx] = { ...ln, quantity: e.target.value ? +e.target.value : null };
                        setActive({ ...active, lines: copy });
                      }}
                    />
                  </label>
                  <label>
                    Unit
                    <input
                      disabled={active.status !== "Draft"}
                      value={ln.unit || ""}
                      onChange={(e) => {
                        const copy = [...active.lines];
                        copy[idx] = { ...ln, unit: e.target.value || null };
                        setActive({ ...active, lines: copy });
                      }}
                    />
                  </label>
                  <label>
                    Rate (₹)
                    <input
                      type="number"
                      disabled={active.status !== "Draft"}
                      value={ln.unit_price ?? ""}
                      onChange={(e) => {
                        const copy = [...active.lines];
                        copy[idx] = { ...ln, unit_price: e.target.value ? +e.target.value : null };
                        setActive({ ...active, lines: copy });
                      }}
                    />
                  </label>
                  <label>
                    GST %
                    <input
                      type="number"
                      disabled={active.status !== "Draft"}
                      value={ln.tax_rate ?? 0}
                      onChange={(e) => {
                        const copy = [...active.lines];
                        copy[idx] = { ...ln, tax_rate: +e.target.value || 0 };
                        setActive({ ...active, lines: copy });
                      }}
                    />
                  </label>
                  {active.status === "Draft" && active.lines.length > 1 && (
                    <button
                      type="button"
                      aria-label="Remove line"
                      className="text-red-600 pb-2"
                      onClick={() => setActive({ ...active, lines: active.lines.filter((_, j) => j !== idx) })}
                    >
                      <Trash2 size={15} />
                    </button>
                  )}
                </div>
              ))}
              {active.status === "Draft" && (
                <button
                  type="button"
                  className="link justify-self-start text-sm"
                  onClick={() =>
                    setActive({
                      ...active,
                      lines: [
                        ...active.lines,
                        { kind: "item", product_id: null, name: "New Item", quantity: 1, unit: "pcs", unit_price: 0, discount_pct: 0, discount_fixed: 0, tax_rate: 0, optional: false },
                      ],
                    })
                  }
                >
                  <Plus size={14} /> Add item
                </button>
              )}
            </div>
          </section>

          <div className="grid gap-4">
            <section className="grid gap-2 text-sm">
              <b>Quotation Summary</b>
              <div className="flex justify-between"><span>Customer</span><b>{active.customer_snapshot?.name || "Unspecified"}</b></div>
              <div className="flex justify-between"><span>Subtotal</span><span>{inr(active.totals?.subtotal)}</span></div>
              <div className="flex justify-between"><span>Tax</span><span>{inr(active.totals?.tax_total)}</span></div>
              <div className="flex justify-between text-base border-t border-slate-200 pt-2">
                <b>Grand Total</b><b>{inr(active.totals?.grand_total)}</b>
              </div>
              <p className="text-xs text-slate-500">{active.totals?.amount_in_words}</p>
            </section>

            {owner && margin && (
              <section className="grid gap-1.5 text-sm border-slate-300 bg-slate-50">
                <b>Private Margin (Owner Only)</b>
                <p className="text-xs text-slate-500">{margin.cost_coverage}</p>
                <div className="flex justify-between"><span>Gross Profit</span><b>{inr(margin.gross_profit)}</b></div>
                <div className="flex justify-between"><span>Gross Margin</span><b>{margin.gross_margin_pct != null ? `${margin.gross_margin_pct}%` : "—"}</b></div>
              </section>
            )}

            <section className="grid gap-2 text-sm">
              <b>Share Message</b>
              <textarea rows={4} readOnly value={shareMsg} />
              <Button
                type="button"
                variant="outline"
                onClick={() => {
                  navigator.clipboard?.writeText(shareMsg);
                  setCopied(true);
                }}
              >
                <Copy size={14} /> {copied ? "Copied" : "Copy for WhatsApp"}
              </Button>
            </section>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="grid gap-5">
      <section className="grid gap-3">
        <b>Create Quotation from Customer Enquiry</b>
        <form className="grid gap-3" onSubmit={createFromEnquiry}>
          <div className="grid md:grid-cols-[260px_1fr] gap-3">
            <input
              placeholder="Customer name (optional)"
              value={enqCustomer}
              onChange={(e) => setEnqCustomer(e.target.value)}
            />
            <input
              required
              placeholder="e.g. Havells 1.5 red wire 10 coil, Anchor Roma 6A switch 50 pcs"
              value={enqRaw}
              onChange={(e) => setEnqRaw(e.target.value)}
            />
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <Button type="submit" disabled={busy}>
              <FileText size={15} /> Create quotation draft
            </Button>
            <Button
              type="button"
              variant="outline"
              disabled={busy}
              onClick={async () => {
                setBusy(true);
                setErr("");
                try {
                  const q = await request("/quotations", {
                    subject: "Sales Quotation",
                    lines: [],
                  });
                  setActive(q);
                  await refresh();
                } catch (ex) {
                  setErr((ex as Error).message);
                } finally {
                  setBusy(false);
                }
              }}
            >
              Start blank quotation
            </Button>
            <button
              type="button"
              className="text-xs px-2.5 py-1.5 rounded-md border border-slate-200 hover:border-blue-400 text-slate-600"
              onClick={() => {
                setEnqCustomer("Sharma Traders");
                setEnqRaw("Havells 1.5 red wire 10 coil, 32A DP MCB 15 pcs");
              }}
            >
              Sample: Wire &amp; MCB enquiry
            </button>
            <button
              type="button"
              className="text-xs px-2.5 py-1.5 rounded-md border border-slate-200 hover:border-blue-400 text-slate-600"
              onClick={() => {
                setEnqCustomer("Gupta Electricals");
                setEnqRaw("Anchor Roma 6A switch 50 pcs, Philips 9W LED bulb 40 pcs");
              }}
            >
              Sample: Switches &amp; LED
            </button>
          </div>
        </form>
        {err && <p className="text-red-600 text-sm">{err}</p>}
      </section>

      <section className="grid gap-3">
        <b>Recent Quotations ({list.length})</b>
        <div className="overflow-auto -mx-5">
          <table>
            <thead>
              <tr>
                <th>Number</th>
                <th>Customer</th>
                <th>Date</th>
                <th>Total</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {list.map((q) => (
                <tr key={q.id} className="cursor-pointer" onClick={() => openQuote(q.id)}>
                  <td><button className="link">{q.number}</button></td>
                  <td>{q.customer_snapshot?.name || "—"}</td>
                  <td>{q.created.slice(0, 10)}</td>
                  <td>{inr(q.totals?.grand_total)}</td>
                  <td>{q.status}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {list.length === 0 && <p className="p-6 text-center text-slate-500">No quotations yet. Enter an enquiry above to create your first quotation.</p>}
        </div>
      </section>
    </div>
  );
}
