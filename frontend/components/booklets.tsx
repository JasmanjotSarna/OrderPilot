"use client";
import { useEffect, useState } from "react";
import { BookOpen, Download, Plus } from "lucide-react";
import { Button } from "./ui/button";

export function BookletsView({
  api,
  headers,
  owner,
  request,
}: {
  api: string;
  headers: Record<string, string>;
  owner: boolean;
  request: (path: string, body?: unknown, method?: string) => Promise<any>;
}) {
  const [booklets, setBooklets] = useState<any[]>([]);
  const [priceLists, setPriceLists] = useState<any[]>([]);
  const [title, setTitle] = useState("Electrical Product Catalogue");
  const [subtitle, setSubtitle] = useState("Wholesale & Project Supply");
  const [template, setTemplate] = useState("wholesale");
  const [showPrices, setShowPrices] = useState(true);
  const [priceListId, setPriceListId] = useState("");
  const [plName, setPlName] = useState("");
  const [plDisc, setPlDisc] = useState("10");
  const [err, setErr] = useState("");

  async function refresh() {
    try {
      setBooklets(await request("/booklets"));
      setPriceLists(await request("/price-lists"));
    } catch (e) {
      setErr((e as Error).message);
    }
  }

  useEffect(() => {
    request("/booklets")
      .then(setBooklets)
      .catch((e) => setErr((e as Error).message));
    request("/price-lists")
      .then(setPriceLists)
      .catch(() => {});
  }, [request]);

  async function downloadBooklet(id: number, tpl: string) {
    const r = await fetch(`${api}/booklets/${id}/pdf`, { method: "POST", headers: { ...headers } });
    if (!r.ok) {
      setErr("Could not generate booklet PDF");
      return;
    }
    const blob = await r.blob();
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `Booklet-${id}-${tpl}.pdf`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 30000);
  }

  return (
    <div className="grid gap-5">
      {err && <p className="text-red-600 text-sm">{err}</p>}
      <section className="grid gap-4">
        <b>Create Product Booklet / Price List PDF</b>
        <form
          className="grid md:grid-cols-2 gap-3"
          onSubmit={async (e) => {
            e.preventDefault();
            const res = await request("/booklets", {
              title,
              subtitle,
              template,
              show_prices: showPrices,
              price_list_id: priceListId ? +priceListId : null,
              product_ids: [],
            });
            await refresh();
            await downloadBooklet(res.id, template);
          }}
        >
          <label>
            Booklet Title
            <input required value={title} onChange={(e) => setTitle(e.target.value)} />
          </label>
          <label>
            Subtitle
            <input value={subtitle} onChange={(e) => setSubtitle(e.target.value)} />
          </label>
          <label>
            Design Template
            <select value={template} onChange={(e) => setTemplate(e.target.value)}>
              <option value="editorial">Template A · Premium Editorial</option>
              <option value="wholesale">Template B · Professional Wholesale</option>
              <option value="compact_price">Template C · Compact Price List</option>
              <option value="visual_grid">Template D · Visual Product Grid</option>
              <option value="promotional">Template E · Promotional Collection</option>
            </select>
          </label>
          <label>
            Price List (optional)
            <select value={priceListId} onChange={(e) => setPriceListId(e.target.value)}>
              <option value="">Base Catalogue Prices</option>
              {priceLists.map((pl) => (
                <option key={pl.id} value={pl.id}>
                  {pl.name} ({pl.discount_pct}% off)
                </option>
              ))}
            </select>
          </label>
          <label className="flex items-center gap-2 md:col-span-2">
            <input
              type="checkbox"
              className="!w-auto"
              checked={showPrices}
              onChange={(e) => setShowPrices(e.target.checked)}
            />
            Include selling prices in booklet (uncheck for price-free catalogue)
          </label>
          <Button type="submit" className="justify-self-start">
            <BookOpen size={15} /> Generate &amp; Download PDF
          </Button>
        </form>
      </section>

      <div className="grid md:grid-cols-2 gap-5">
        <section className="grid gap-3">
          <b>Generated Booklets ({booklets.length})</b>
          {booklets.map((b) => (
            <div key={b.id} className="flex items-center justify-between border border-slate-200 rounded-lg px-3 py-2 text-sm">
              <div>
                <div className="font-medium">{b.title}</div>
                <div className="text-xs text-slate-500">{b.template} · {b.show_prices ? "With prices" : "Price-free"}</div>
              </div>
              <Button type="button" variant="outline" onClick={() => downloadBooklet(b.id, b.template)}>
                <Download size={14} /> PDF
              </Button>
            </div>
          ))}
        </section>

        <section className="grid gap-3">
          <b>Customer &amp; Dealer Price Lists ({priceLists.length})</b>
          {owner && (
            <form
              className="flex gap-2"
              onSubmit={async (e) => {
                e.preventDefault();
                if (!plName.trim()) return;
                await request("/price-lists", { name: plName, kind: "dealer", discount_pct: +plDisc || 0 });
                setPlName("");
                refresh();
              }}
            >
              <input placeholder="Price list name" value={plName} onChange={(e) => setPlName(e.target.value)} />
              <input type="number" className="!w-24" placeholder="Disc %" value={plDisc} onChange={(e) => setPlDisc(e.target.value)} />
              <Button type="submit"><Plus size={14} /></Button>
            </form>
          )}
          {priceLists.map((pl) => (
            <div key={pl.id} className="flex items-center justify-between border border-slate-200 rounded-lg px-3 py-2 text-sm">
              <span>{pl.name} · {pl.discount_pct}% discount</span>
              <button
                type="button"
                className="link text-xs"
                onClick={async () => {
                  const r = await fetch(`${api}/price-lists/${pl.id}/excel`, { headers: { ...headers } });
                  const blob = await r.blob();
                  const a = document.createElement("a");
                  a.href = URL.createObjectURL(blob);
                  a.download = `PriceList-${pl.id}.xlsx`;
                  a.click();
                  setTimeout(() => URL.revokeObjectURL(a.href), 30000);
                }}
              >
                Excel
              </button>
            </div>
          ))}
        </section>
      </div>
    </div>
  );
}

export function BusinessProfileView({
  owner,
  request,
}: {
  owner: boolean;
  request: (path: string, body?: unknown, method?: string) => Promise<any>;
}) {
  const [prof, setProf] = useState<any>(null);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    request("/business-profile").then(setProf).catch(() => {});
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  if (!prof) return <p>Loading business profile…</p>;
  return (
    <section className="grid gap-4">
      <div className="bar">
        <div>
          <h2>Business Profile &amp; Branding</h2>
          <p className="text-xs text-slate-500">Configured once and reused across Quotations, Confirmations, and Product Booklets.</p>
        </div>
        {saved && <span className="text-emerald-700 text-sm font-medium">Profile saved</span>}
      </div>
      <form
        className="grid md:grid-cols-2 gap-3"
        onSubmit={async (e) => {
          e.preventDefault();
          await request("/business-profile", prof, "PUT");
          setSaved(true);
        }}
      >
        <label>
          Legal Business Name
          <input disabled={!owner} value={prof.legal_name || ""} onChange={(e) => setProf({ ...prof, legal_name: e.target.value })} />
        </label>
        <label>
          GSTIN
          <input disabled={!owner} value={prof.gstin || ""} onChange={(e) => setProf({ ...prof, gstin: e.target.value })} />
        </label>
        <label>
          Phone
          <input disabled={!owner} value={prof.phone || ""} onChange={(e) => setProf({ ...prof, phone: e.target.value })} />
        </label>
        <label>
          Email
          <input disabled={!owner} value={prof.email || ""} onChange={(e) => setProf({ ...prof, email: e.target.value })} />
        </label>
        <label>
          Brand Primary Colour
          <input type="color" disabled={!owner} value={prof.branding?.primary_color || "#2563EB"} onChange={(e) => setProf({ ...prof, branding: { ...prof.branding, primary_color: e.target.value } })} />
        </label>
        <label>
          Bank Account Number (Masked for non-owners)
          <input disabled={!owner} value={prof.banking?.account_number || ""} onChange={(e) => setProf({ ...prof, banking: { ...prof.banking, account_number: e.target.value } })} />
        </label>
        {owner && <Button type="submit" className="justify-self-start md:col-span-2">Save Business Profile</Button>}
      </form>
    </section>
  );
}
