"use client";
import { useEffect, useState } from "react";
import { Phone, Repeat, User } from "lucide-react";
import { Button } from "./ui/button";

type CustomerRow = { id: number; name: string };
type CustomerProfile = {
  id: number;
  name: string;
  contact_person: string | null;
  phone: string | null;
  email: string | null;
  address: string | null;
  notes: string | null;
  order_count: number;
  approved_value: number;
  avg_order_value: number | null;
  last_order_date: string | null;
  frequent_products: { name: string; count: number }[];
  last_prices: { sku: string; name: string; price: number | null; unit: string | null; date: string }[];
  aliases: { id: number; alias: string; product_id: number }[];
  orders: { id: number; created: string; status: string; items: number }[];
};

const inr = (n: number) =>
  new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 2 }).format(n);

export function CustomersView({
  request,
  onOpenOrder,
}: {
  request: (path: string, body?: unknown, method?: string) => Promise<any>;
  onOpenOrder: (id: number) => void;
}) {
  const [list, setList] = useState<CustomerRow[]>([]);
  const [q, setQ] = useState("");
  const [selected, setSelected] = useState<CustomerProfile | null>(null);
  const [err, setErr] = useState("");
  const [editing, setEditing] = useState(false);

  useEffect(() => {
    request("/customers?limit=100&q=" + encodeURIComponent(q))
      .then((rows: CustomerRow[]) => {
        setList(rows);
        if (!selected && rows.length > 0) {
          request(`/customers/${rows[0].id}`).then(setSelected).catch(() => {});
        }
      })
      .catch((e) => setErr(e.message));
  }, [q, request, selected]);

  async function loadProfile(id: number) {
    setErr("");
    setEditing(false);
    try {
      setSelected(await request(`/customers/${id}`));
    } catch (e) {
      setErr((e as Error).message);
    }
  }

  return (
    <div className="grid lg:grid-cols-[320px_1fr] gap-5 items-start">
      <section className="grid gap-3">
        <b>Customers ({list.length})</b>
        <input
          placeholder="Search customer…"
          value={q}
          onChange={(e) => setQ(e.target.value)}
        />
        <div className="grid gap-1 max-h-[540px] overflow-y-auto">
          {list.map((c) => (
            <button
              key={c.id}
              type="button"
              onClick={() => loadProfile(c.id)}
              className={`text-left px-3 py-2 rounded-lg flex items-center gap-2 ${
                selected?.id === c.id ? "bg-blue-50 text-blue-700 font-medium" : "hover:bg-slate-100"
              }`}
            >
              <User size={15} />
              <span className="truncate">{c.name}</span>
            </button>
          ))}
          {list.length === 0 && <p className="text-slate-500 text-sm">No customers found.</p>}
        </div>
      </section>
      <section className="grid gap-4">
        {err && <p className="text-red-600">{err}</p>}
        {!selected ? (
          <p className="text-slate-500">Select a customer to view order history, last selling prices, aliases, and contact details.</p>
        ) : (
          <>
            <div className="bar">
              <div>
                <h2>{selected.name}</h2>
                <p>
                  {selected.order_count} orders · Approved value {inr(selected.approved_value)}
                  {selected.avg_order_value !== null ? ` · Avg ${inr(selected.avg_order_value)}` : ""}
                </p>
              </div>
              <Button type="button" variant="outline" onClick={() => setEditing(!editing)}>
                {editing ? "Cancel" : "Edit contact"}
              </Button>
            </div>
            {editing ? (
              <form
                className="grid gap-3 md:grid-cols-2"
                onSubmit={async (e) => {
                  e.preventDefault();
                  const f = new FormData(e.currentTarget);
                  await request(
                    `/customers/${selected.id}`,
                    {
                      contact_person: f.get("contact_person") || null,
                      phone: f.get("phone") || null,
                      email: f.get("email") || null,
                      address: f.get("address") || null,
                      notes: f.get("notes") || null,
                    },
                    "PUT",
                  );
                  await loadProfile(selected.id);
                }}
              >
                <label>Contact person<input name="contact_person" defaultValue={selected.contact_person || ""} /></label>
                <label>Phone<input name="phone" defaultValue={selected.phone || ""} /></label>
                <label>Email<input name="email" defaultValue={selected.email || ""} /></label>
                <label>Address<input name="address" defaultValue={selected.address || ""} /></label>
                <label className="md:col-span-2">Internal notes<textarea name="notes" rows={2} defaultValue={selected.notes || ""} /></label>
                <Button className="justify-self-start">Save contact</Button>
              </form>
            ) : (
              <div className="text-sm text-slate-600 flex flex-wrap gap-4">
                {selected.contact_person && <span>Contact: {selected.contact_person}</span>}
                {selected.phone && <span className="flex items-center gap-1"><Phone size={14} /> {selected.phone}</span>}
                {selected.email && <span>{selected.email}</span>}
                {selected.address && <span>{selected.address}</span>}
                {selected.notes && <span>Notes: {selected.notes}</span>}
              </div>
            )}
            <div className="grid md:grid-cols-2 gap-4">
              <div className="border border-slate-200 rounded-lg p-3 grid gap-2">
                <b>Customer-specific aliases ({selected.aliases.length})</b>
                {selected.aliases.map((a) => (
                  <div key={a.id} className="text-sm flex justify-between">
                    <span>“{a.alias}”</span>
                    <span className="text-slate-500">Product #{a.product_id}</span>
                  </div>
                ))}
                {selected.aliases.length === 0 && <p className="text-xs text-slate-500">No customer-specific aliases yet.</p>}
              </div>
              <div className="border border-slate-200 rounded-lg p-3 grid gap-2">
                <b>Last approved prices</b>
                {selected.last_prices.map((lp) => (
                  <div key={lp.sku} className="text-sm flex justify-between">
                    <span className="truncate">{lp.name}</span>
                    <span>{lp.price !== null ? inr(lp.price) : "—"}</span>
                  </div>
                ))}
                {selected.last_prices.length === 0 && <p className="text-xs text-slate-500">No approved pricing history yet.</p>}
              </div>
            </div>
            <div className="grid gap-2">
              <b>Recent orders</b>
              {selected.orders.map((o) => (
                <div key={o.id} className="flex items-center justify-between border border-slate-200 rounded-lg px-3 py-2 text-sm">
                  <button type="button" className="link" onClick={() => onOpenOrder(o.id)}>
                    OP-{String(o.id).padStart(4, "0")} · {o.status} · {o.items} items
                  </button>
                  <Button
                    type="button"
                    variant="outline"
                    onClick={async () => {
                      const res = await request(`/orders/${o.id}/repeat`, {});
                      onOpenOrder(res.id);
                    }}
                  >
                    <Repeat size={14} /> Repeat order
                  </Button>
                </div>
              ))}
            </div>
          </>
        )}
      </section>
    </div>
  );
}
