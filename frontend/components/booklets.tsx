"use client";
import { useEffect, useState } from "react";
import { BookOpen, Check, ChevronLeft, ChevronRight, Download, Plus, Save, ZoomIn, ZoomOut } from "lucide-react";
import { Button } from "./ui/button";

type ProductItem = {
  id: number;
  sku: string;
  name: string;
  brand: string | null;
  unit: string | null;
  price: number | null;
};

const TEMPLATES = [
  { id: "executive_minimal", name: "Executive Minimal", desc: "Clean tables, restrained ink", cover: false },
  { id: "modern_corporate", name: "Modern Corporate", desc: "Branded headers & structured rows", cover: true },
  { id: "visual_catalogue", name: "Visual Catalogue", desc: "Spacious product rows", cover: true },
  { id: "wholesale_price", name: "Wholesale Price List", desc: "High-density SKU & rate sheet", cover: false },
  { id: "premium_editorial", name: "Premium Editorial", desc: "Spacious editorial layout", cover: true },
  { id: "ink_saving", name: "Ink-Saving Print", desc: "High-contrast print-friendly", cover: false },
];

const inr = (n: number | null | undefined) =>
  n == null
    ? "—"
    : new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 2 }).format(n);

// Preserve decimal input through percentage application, rounding half-up once to paise.
function dealerRate(price: number | null, discount: number) {
  if (price == null) return null;
  function fraction(n: number) {
    const [mantissa, power = "0"] = String(n).split("e");
    const [whole, decimal = ""] = mantissa.split(".");
    const scale = decimal.length - Number(power);
    return [BigInt(whole + decimal) * 10n ** BigInt(Math.max(0, -scale)), 10n ** BigInt(Math.max(0, scale))];
  }
  const [amount, scale] = fraction(price);
  const [pct, divisor] = fraction(discount);
  const denominator = scale * divisor;
  return Number((amount * (100n * divisor - pct) + denominator / 2n) / denominator) / 100;
}

export function BookletsView({
  initialBrand = "",
  api,
  headers,
  owner,
  request,
}: {
  initialBrand?: string;
  api: string;
  headers: Record<string, string>;
  owner: boolean;
  request: (path: string, body?: unknown, method?: string) => Promise<any>;
}) {
  const [booklets, setBooklets] = useState<any[]>([]);
  const [priceLists, setPriceLists] = useState<any[]>([]);
  const [allProducts, setAllProducts] = useState<ProductItem[]>([]);
  const [bizProf, setBizProf] = useState<any>(null);

  const [activeId, setActiveId] = useState<number | null>(null);
  const [title, setTitle] = useState("Electrical Product Catalogue");
  const [subtitle, setSubtitle] = useState("Wholesale & Project Supply");
  const [template, setTemplate] = useState("modern_corporate");
  const [showPrices, setShowPrices] = useState(true);
  const [priceListId, setPriceListId] = useState("");
  const [selectionMode, setSelectionMode] = useState<"all" | "custom">(initialBrand ? "custom" : "all");
  const [selectedIds, setSelectedIds] = useState<number[]>([]);
  const [prodSearch, setProdSearch] = useState("");
  const [brandFilter, setBrandFilter] = useState(initialBrand);

  const [previewPage, setPreviewPage] = useState(0);
  const [zoom, setZoom] = useState(100);
  const [saving, setSaving] = useState(false);
  const [downloading, setDownloading] = useState(false);
  const [savedMsg, setSavedMsg] = useState("");
  const [err, setErr] = useState("");

  const [plName, setPlName] = useState("");
  const [plDisc, setPlDisc] = useState("10");

  async function refresh() {
    try {
      const [bks, pls] = await Promise.all([request("/booklets"), request("/price-lists")]);
      setBooklets(bks);
      setPriceLists(pls);
    } catch (e) {
      setErr((e as Error).message);
    }
  }

  useEffect(() => {
    request("/booklets").then(setBooklets).catch((e) => setErr((e as Error).message));
    request("/price-lists").then(setPriceLists).catch(() => {});
    const controller = new AbortController();
    async function loadCatalogue() {
      const rows: ProductItem[] = [];
      while (!controller.signal.aborted) {
        const result = await request("/products?size=100&offset=" + rows.length);
        rows.push(...result.items);
        if (!result.more) {
          if (!controller.signal.aborted) {
            setAllProducts(rows);
            if (initialBrand) setSelectedIds(rows.filter(p => p.brand === initialBrand).map(p => p.id));
          }
          return;
        }
        if (!result.items.length) throw Error("Catalogue changed. Reload to continue.");
      }
    }
    loadCatalogue().catch(e => setErr(e.message));
    request("/business-profile").then(setBizProf).catch(() => {});
    return () => controller.abort();
  }, [request, initialBrand]);

  const brands = [...new Set(allProducts.map((p) => p.brand).filter((b): b is string => !!b))];
  const filteredCatalog = allProducts.filter((p) => {
    if (brandFilter && p.brand !== brandFilter) return false;
    if (prodSearch.trim()) {
      const s = prodSearch.toLowerCase();
      return p.name.toLowerCase().includes(s) || p.sku.toLowerCase().includes(s);
    }
    return true;
  });

  const chosenProducts =
    selectionMode === "all"
      ? allProducts
      : allProducts.filter((p) => selectedIds.includes(p.id));

  const selectedTpl = TEMPLATES.find((t) => t.id === template) || TEMPLATES[1];
  const hasCover = selectedTpl.cover;
  const perPage = template === "wholesale_price" || template === "ink_saving" ? 18 : template === "visual_catalogue" ? 8 : 12;
  const productPages = Math.max(1, Math.ceil(chosenProducts.length / perPage));
  const totalPages = (hasCover ? 1 : 0) + productPages;
  const safePage = Math.min(previewPage, totalPages - 1);

  const bizDisplayName =
    bizProf?.legal_name && !/workspace|test/i.test(bizProf.legal_name)
      ? bizProf.legal_name
      : "OrderPilot Sample Business";
  const brandColor = template === "ink_saving" ? "#101828" : bizProf?.branding?.primary_color || "#245BFF";

  const activePl = priceLists.find((pl) => String(pl.id) === priceListId);
  const discPct = activePl ? Number(activePl.discount_pct || 0) : 0;

  async function saveDraft(): Promise<number | null> {
    setSaving(true);
    setErr("");
    setSavedMsg("");
    try {
      const res = await request("/booklets", {
        title: title.trim() || "Product Catalogue",
        subtitle,
        template,
        show_prices: showPrices,
        price_list_id: priceListId ? +priceListId : null,
        selection_mode: selectionMode === "all" ? "ALL_PRODUCTS" : "SELECTED_PRODUCTS",
        product_ids: selectionMode === "custom" ? selectedIds : [],
      });
      setActiveId(res.id);
      setSavedMsg("Draft saved");
      await refresh();
      return res.id;
    } catch (e) {
      setErr((e as Error).message);
      return null;
    } finally {
      setSaving(false);
    }
  }

  const [proof, setProof] = useState("");
  useEffect(() => () => { if (proof) URL.revokeObjectURL(proof); }, [proof]);
  async function downloadPdf(explicitId?: number, preview = false) {
    if (downloading) return;
    setDownloading(true);
    setErr("");
    try {
      const targetId = explicitId ?? activeId ?? (await saveDraft());
      if (!targetId) return;
      const r = await fetch(`${api}/booklets/${targetId}/pdf`, { method: "POST", headers: { ...headers } });
      if (!r.ok) throw Error("Could not generate booklet PDF. Please try again.");
      const blob = await r.blob();
      if (preview) { setProof(URL.createObjectURL(blob)); return; }
      const safeBiz = bizDisplayName.replace(/[^a-zA-Z0-9]+/g, "_").replace(/^_|_$/g, "");
      const safeTitle = (title || "Catalogue").replace(/[^a-zA-Z0-9]+/g, "_").replace(/^_|_$/g, "");
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = `${safeBiz}_${safeTitle}_${template}.pdf`;
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 30000);
    } catch (e) {
      setErr((e as Error).message);
    } finally {
      setDownloading(false);
    }
  }

  const pageSliceStart = (hasCover ? safePage - 1 : safePage) * perPage;
  const pageProducts = chosenProducts.slice(Math.max(0, pageSliceStart), Math.max(0, pageSliceStart) + perPage);

  return (
    <div className="grid gap-5">
      {/* Top Studio Toolbar */}
      <div className="bg-white border border-[#E2E6EC] rounded-xl px-4 py-3 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3 flex-wrap">
          <BookOpen size={18} className="text-[#245BFF]" />
          <input
            aria-label="Document title"
            value={title}
            onChange={(e) => {
              setTitle(e.target.value);
              setActiveId(null);
            }}
            className="!w-64 sm:!w-80 font-semibold text-sm"
          />
          <span className="text-xs px-2 py-0.5 rounded-md bg-[#F7F8FA] border border-[#E2E6EC] text-[#526071]">
            {activeId ? `Saved #${activeId}` : "Draft"}
          </span>
          {activeId && savedMsg && <span className="text-xs text-[#087A55] font-medium">{savedMsg}</span>}
        </div>
        <div className="flex items-center gap-2">
          <Button type="button" variant="outline" disabled={saving || !chosenProducts.length} onClick={saveDraft}>
            <Save size={14} /> {saving ? "Saving…" : "Save Draft"}
          </Button>
          {proof && <dialog ref={el => { if (el && !el.open) el.showModal(); }} onClose={() => setProof("")} className="m-auto w-[95vw] h-[94vh] p-3 rounded-xl">
            <Button type="button" onClick={() => setProof("")}>Close preview</Button>
            <iframe src={proof} title="Exported PDF preview" className="w-full h-[90%] mt-2" />
          </dialog>}
          <Button type="button" variant="outline" disabled={saving || downloading || !chosenProducts.length} onClick={() => downloadPdf(undefined,true)}>Preview PDF</Button>
          <Button type="button" disabled={saving || downloading || chosenProducts.length === 0} onClick={() => downloadPdf()}>
            <Download size={14} /> {downloading ? "Preparing PDF…" : "Download PDF"}
          </Button>
        </div>
      </div>

      {!bizProf?.legal_name && (
        <div className="text-xs bg-amber-50 border border-amber-200 text-[#A85B00] rounded-lg px-3.5 py-2.5">
          Business profile is not configured yet—PDFs will use &ldquo;OrderPilot Sample Business&rdquo;. Add your company name and GSTIN in Settings.
        </div>
      )}
      {err && <div role="alert" className="text-sm text-[#C73535] bg-red-50 border border-red-200 rounded-lg px-3.5 py-2.5">{err}</div>}

      {/* Studio Split: Left Settings & Products | Centre Live A4 Preview */}
      <div className="grid lg:grid-cols-12 gap-5 items-start">
        {/* Left Panel */}
        <div className="lg:col-span-5 grid gap-4">
          <section className="grid gap-3">
            <b className="text-sm">1. Template ({TEMPLATES.length} layouts)</b>
            <div className="grid grid-cols-2 gap-2">
              {TEMPLATES.map((t) => (
                <button
                  key={t.id}
                  type="button"
                  onClick={() => {
                    setTemplate(t.id);
                    setPreviewPage(0);
                    setActiveId(null);
                  }}
                  className={`p-2.5 rounded-lg border text-left transition-colors ${
                    template === t.id
                      ? "border-[#245BFF] bg-[#EEF3FF]"
                      : "border-[#E2E6EC] bg-white hover:border-slate-300"
                  }`}
                >
                  <div className="text-xs font-semibold text-[#101828] flex items-center justify-between">
                    <span>{t.name}</span>
                    {template === t.id && <Check size={12} className="text-[#245BFF]" />}
                  </div>
                  <div className="text-[11px] text-[#526071] mt-0.5">{t.desc}</div>
                </button>
              ))}
            </div>
          </section>

          <section className="grid gap-3">
            <b className="text-sm">2. Details &amp; Pricing</b>
            <label className="text-xs">
              Subtitle
              <input value={subtitle} onChange={(e) => { setSubtitle(e.target.value); setActiveId(null); }} />
            </label>
            <label className="text-xs">
              Price List
              <select value={priceListId} onChange={(e) => { setPriceListId(e.target.value); setActiveId(null); }}>
                <option value="">Base Catalogue Prices</option>
                {priceLists.map((pl) => (
                  <option key={pl.id} value={pl.id}>
                    {pl.name} ({pl.discount_pct}% off)
                  </option>
                ))}
              </select>
            </label>
            <label className="flex items-center gap-2 text-xs">
              <input
                type="checkbox"
                className="!w-auto"
                checked={showPrices}
                onChange={(e) => { setShowPrices(e.target.checked); setActiveId(null); }}
              />
              Include selling prices in booklet
            </label>
          </section>

          <section className="grid gap-3">
            <div className="flex items-center justify-between">
              <b className="text-sm">3. Products ({chosenProducts.length} selected)</b>
              <div className="flex gap-1 text-xs">
                <button
                  type="button"
                  onClick={() => { setSelectionMode("all"); setActiveId(null); }}
                  className={`px-2 py-1 rounded border ${selectionMode === "all" ? "bg-[#101828] text-white border-[#101828]" : "border-[#E2E6EC]"}`}
                >
                  All ({allProducts.length})
                </button>
                <button
                  type="button"
                  onClick={() => { setSelectionMode("custom"); setActiveId(null); }}
                  className={`px-2 py-1 rounded border ${selectionMode === "custom" ? "bg-[#101828] text-white border-[#101828]" : "border-[#E2E6EC]"}`}
                >
                  Custom ({selectedIds.length})
                </button>
              </div>
            </div>
            {selectionMode === "custom" && (
              <div className="grid gap-2">
                <div className="flex gap-2">
                  <input placeholder="Filter SKU or name" value={prodSearch} onChange={(e) => setProdSearch(e.target.value)} />
                  <select className="!w-36" value={brandFilter} onChange={(e) => setBrandFilter(e.target.value)}>
                    <option value="">All brands</option>
                    {brands.map((b) => <option key={b} value={b}>{b}</option>)}
                  </select>
                </div>
                <div className="flex justify-between text-xs text-[#245BFF]">
                  <button type="button" onClick={() => { setActiveId(null); setSelectedIds(filteredCatalog.map((p) => p.id)); }}>Select visible</button>
                  <button type="button" onClick={() => { setActiveId(null); setSelectedIds([]); }}>Clear</button>
                </div>
                <div className="max-h-48 overflow-y-auto border border-[#E2E6EC] rounded-lg divide-y divide-[#E2E6EC] text-xs">
                  {filteredCatalog.map((p) => {
                    const checked = selectedIds.includes(p.id);
                    return (
                      <label key={p.id} className="flex items-center gap-2 px-2.5 py-1.5 cursor-pointer hover:bg-[#F7F8FA]">
                        <input
                          type="checkbox"
                          className="!w-auto"
                          checked={checked}
                          onChange={() => {
                            setActiveId(null);
                            setSelectedIds((prev) =>
                              checked ? prev.filter((id) => id !== p.id) : [...prev, p.id],
                            ); }
                          }
                        />
                        <span className="truncate flex-1">{p.name}</span>
                        <span className="font-mono text-[#526071]">{p.sku}</span>
                      </label>
                    );
                  })}
                </div>
              </div>
            )}
          </section>
        </div>

        {/* Centre Live A4 Preview */}
        <div className="lg:col-span-7 bg-[#F4F5F7] border border-[#E2E6EC] rounded-2xl p-4 sm:p-6 grid gap-4">
          <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
            <div className="flex items-center gap-2">
              <button
                type="button"
                disabled={safePage === 0}
                onClick={() => setPreviewPage((p) => Math.max(0, p - 1))}
                className="p-1.5 rounded border border-[#E2E6EC] bg-white disabled:opacity-40"
                aria-label="Previous page"
              >
                <ChevronLeft size={14} />
              </button>
              <span className="font-medium text-[#101828]">
                Layout sketch {safePage + 1} of {totalPages}
              </span>
              <button
                type="button"
                disabled={safePage >= totalPages - 1}
                onClick={() => setPreviewPage((p) => Math.min(totalPages - 1, p + 1))}
                className="p-1.5 rounded border border-[#E2E6EC] bg-white disabled:opacity-40"
                aria-label="Next page"
              >
                <ChevronRight size={14} />
              </button>
            </div>
            <div className="flex items-center gap-1.5">
              <button
                type="button"
                onClick={() => setZoom((z) => Math.max(75, z - 15))}
                className="p-1.5 rounded border border-[#E2E6EC] bg-white"
                aria-label="Zoom out"
              >
                <ZoomOut size={14} />
              </button>
              <span className="tabular-nums w-10 text-center">{zoom}%</span>
              <button
                type="button"
                onClick={() => setZoom((z) => Math.min(115, z + 15))}
                className="p-1.5 rounded border border-[#E2E6EC] bg-white"
                aria-label="Zoom in"
              >
                <ZoomIn size={14} />
              </button>
            </div>
          </div>

          <p className="text-xs text-slate-600">Use Preview PDF to check exact page breaks and print layout.</p>
          <div className="flex justify-center overflow-x-auto py-2">
            <div
              className={`w-full max-w-[540px] aspect-[1/1.414] rounded-lg shadow-lg border border-[#E2E6EC] flex flex-col justify-between overflow-hidden transition-transform origin-top ${
                hasCover && safePage === 0 && template === "premium_editorial"
                  ? "bg-[#0B1220] text-white"
                  : "bg-white text-[#101828]"
              }`}
              style={{ transform: `scale(${zoom / 100})` }}
            >
              {hasCover && safePage === 0 ? (
                <div className="p-8 flex flex-col justify-between h-full">
                  <div>
                    <div className="h-2 -mx-8 -mt-8 mb-8" style={{ background: brandColor }} />
                    <div className="text-xs font-bold uppercase tracking-wider" style={{ color: template === "premium_editorial" ? "#93C5FD" : brandColor }}>
                      {bizDisplayName}
                    </div>
                    <h3 className="text-2xl font-bold mt-4 leading-tight">{title || "Product Catalogue"}</h3>
                    <p className="text-sm opacity-75 mt-2">{subtitle}</p>
                    <div className="mt-8 rounded-xl border border-current/15 p-4 text-xs grid gap-1.5">
                      <div className="opacity-70 uppercase font-semibold">Catalogue Overview</div>
                      <div className="font-semibold text-sm">{chosenProducts.length} Products · {brands.length} Brands</div>
                      <div className="opacity-80">{showPrices ? "Selling Prices Included (INR)" : "Technical Catalogue (Price-Free)"}</div>
                    </div>
                  </div>
                  <div className="text-[11px] opacity-65 border-t border-current/15 pt-3">
                    {bizDisplayName} · Page 1 of {totalPages}
                  </div>
                </div>
              ) : (
                <div className="p-6 flex flex-col justify-between h-full text-[11px]">
                  <div>
                    <div className="flex items-center justify-between border-b-2 pb-2 mb-3" style={{ borderColor: brandColor }}>
                      <b className="text-xs">{title}</b>
                      <span className="text-[#526071]">{bizDisplayName}</span>
                    </div>
                    {template === "visual_catalogue" ? (
                      <div className="grid grid-cols-2 gap-2.5">
                        {pageProducts.map((p) => {
                          const price = dealerRate(p.price, discPct);
                          return (
                            <div key={p.id} className="border border-[#E2E6EC] rounded-lg p-2.5 bg-[#F7F8FA]">
                              <div className="text-[10px] font-semibold" style={{ color: brandColor }}>{p.brand || "Standard"}</div>
                              <div className="font-semibold text-[#101828] truncate mt-0.5">{p.name}</div>
                              <div className="text-[10px] text-[#526071] mt-1">{p.sku} · {p.unit || "—"}</div>
                              {showPrices && <div className="font-bold mt-1.5">{inr(price)}</div>}
                            </div>
                          );
                        })}
                      </div>
                    ) : (
                      <table className="w-full text-left border-collapse text-[10px]">
                        <thead>
                          <tr className={template === "ink_saving" ? "border-b border-[#101828]" : "bg-[#0F172A] text-white"}>
                            <th className="p-1.5">SKU</th>
                            <th className="p-1.5">Product</th>
                            <th className="p-1.5">Unit</th>
                            {showPrices && <th className="p-1.5 text-right">Rate</th>}
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-[#E2E6EC]">
                          {pageProducts.map((p) => {
                            const price = dealerRate(p.price, discPct);
                            return (
                              <tr key={p.id}>
                                <td className="p-1.5 font-mono text-[#526071]">{p.sku}</td>
                                <td className="p-1.5 font-medium truncate max-w-[180px]">{p.name}</td>
                                <td className="p-1.5">{p.unit || "—"}</td>
                                {showPrices && <td className="p-1.5 text-right font-semibold tabular-nums">{inr(price)}</td>}
                              </tr>
                            );
                          })}
                        </tbody>
                      </table>
                    )}
                  </div>
                  <div className="text-[10px] text-[#526071] border-t border-[#E2E6EC] pt-2 flex justify-between">
                    <span>{bizDisplayName}</span>
                    <span>Layout sketch {safePage + 1} of {totalPages}</span>
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Saved Booklets & Dealer Price Lists */}
      <div className="grid md:grid-cols-2 gap-5">
        <section className="grid gap-3">
          <b>Saved Booklets ({booklets.length})</b>
          {booklets.map((b) => (
            <div key={b.id} className="flex items-center justify-between border border-[#E2E6EC] rounded-lg px-3 py-2 text-sm">
              <div>
                <div className="font-medium">{b.title}</div>
                <div className="text-xs text-[#526071]">
                  {b.template} · {b.product_count ?? 0} products · {b.status || "DRAFT"} · {b.show_prices ? "With prices" : "Price-free"}
                </div>
              </div>
              <div className="flex items-center gap-1.5">
                {b.status !== "FINALISED" && (
                  <Button
                    type="button"
                    variant="outline"
                    onClick={async () => {
                      await request(`/booklets/${b.id}/finalise`, {});
                      await refresh();
                    }}
                  >
                    Finalise
                  </Button>
                )}
                <Button type="button" variant="outline" disabled={downloading} onClick={() => downloadPdf(b.id)}>
                  <Download size={14} /> PDF
                </Button>
              </div>
            </div>
          ))}
          {booklets.length === 0 && (
            <p className="text-xs text-[#526071]">No saved booklets yet. Click Save Draft or Download PDF above.</p>
          )}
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
            <div key={pl.id} className="flex items-center justify-between border border-[#E2E6EC] rounded-lg px-3 py-2 text-sm">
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
  const brandHex = prof.branding?.primary_color || "#245BFF";
  const previewName = prof.legal_name || "Your Business Name";

  return (
    <div className="grid lg:grid-cols-12 gap-5 items-start">
      <section className="lg:col-span-7 grid gap-4">
        <div className="bar">
          <div>
            <h2>Brand Kit &amp; Business Profile</h2>
            <p className="text-xs text-[#526071]">Configured once and reused across Quotations, Confirmations, and Booklets.</p>
          </div>
          {saved && <span className="text-[#087A55] text-sm font-medium">Profile saved</span>}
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
            Legal / Display Business Name
            <input disabled={!owner} value={prof.legal_name || ""} onChange={(e) => { setProf({ ...prof, legal_name: e.target.value }); setSaved(false); }} />
          </label>
          <label>
            GSTIN
            <input disabled={!owner} value={prof.gstin || ""} onChange={(e) => { setProf({ ...prof, gstin: e.target.value }); setSaved(false); }} />
          </label>
          <label>
            Phone
            <input disabled={!owner} value={prof.phone || ""} onChange={(e) => { setProf({ ...prof, phone: e.target.value }); setSaved(false); }} />
          </label>
          <label>
            Email
            <input disabled={!owner} value={prof.email || ""} onChange={(e) => { setProf({ ...prof, email: e.target.value }); setSaved(false); }} />
          </label>
          <label>
            Brand Primary Colour
            <input type="color" disabled={!owner} value={brandHex} onChange={(e) => { setProf({ ...prof, branding: { ...prof.branding, primary_color: e.target.value } }); setSaved(false); }} />
          </label>
          <label>
            Bank Account Number (Masked for non-owners)
            <input disabled={!owner} value={prof.banking?.account_number || ""} onChange={(e) => { setProf({ ...prof, banking: { ...prof.banking, account_number: e.target.value } }); setSaved(false); }} />
          </label>
          {owner && <Button type="submit" className="justify-self-start md:col-span-2">Save Brand Kit</Button>}
        </form>
      </section>

      {/* Live Document Branding Preview */}
      <section className="lg:col-span-5 grid gap-3">
        <b className="text-sm">Live Document Header Preview</b>
        <div className="border border-[#E2E6EC] rounded-xl overflow-hidden bg-white shadow-xs">
          <div className="p-4 text-white" style={{ background: "#0B1220" }}>
            <div className="text-base font-bold">{previewName}</div>
            <div className="text-[11px] text-slate-300 mt-0.5">
              {[prof.phone, prof.email, prof.gstin ? `GSTIN: ${prof.gstin}` : null].filter(Boolean).join(" · ") || "Add phone, email & GSTIN"}
            </div>
          </div>
          <div className="h-1.5" style={{ background: brandHex }} />
          <div className="p-4 text-xs text-[#526071] flex justify-between">
            <span>Sample Quotation / Catalogue Header</span>
            <span className="font-semibold text-[#101828]">A4 Ready</span>
          </div>
        </div>
      </section>
    </div>
  );
}
