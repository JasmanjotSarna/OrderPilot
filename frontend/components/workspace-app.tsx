"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import {
  LayoutDashboard,
  SquarePlus,
  Boxes,
  History,
  Settings,
  Send,
  Plus,
  ArrowRight,
  ChevronRight,
  ClipboardList,
  Clock3,
  CircleCheck,
  PackageSearch,
  Menu,
  X,
  Download,
  Trash2,
  Pencil,
  Database,
  Search,
  ShieldCheck,
  Users,
  BarChart3,
  CheckSquare,
  Sun,
  Moon,
  HelpCircle,
  PanelLeftClose,
  PanelLeftOpen,
  Repeat,
  GitBranch,
  FileText,
  UploadCloud,
  AlertTriangle,
  ChevronLeft,
  Compass,
  BookOpen,
} from "lucide-react";
import Importer from "../components/importer";
import { CustomersView } from "../components/customers";
import { QuotationsView } from "../components/quotations";
import { BookletsView, BusinessProfileView } from "../components/booklets";
import { PilotPanel, type PilotAction } from "../components/pilot-panel";
import { OrderPilotLoader, OrderPilotMark } from "../components/brand";
import {
  ClarificationPanel,
  CommandPalette,
  OnboardingChecklist,
  ShortcutHelpModal,
} from "../components/ux-panels";
import { Button } from "../components/ui/button";
type Product = {
  version?: number;
  barcode?: string | null;
  details?: Record<string, string | boolean>;
  id: number;
  name: string;
  brand: string | null;
  unit: string | null;
  sku: string;
  price: number | null;
  aliases: string[];
};
type Line = {
  status?: string;
  original?: string;
  alternatives?: {
    id: number;
    name: string;
    sku: string;
    method: string;
    score: number;
    missing: string[];
    matched: string[];
    conflicts: string[];
  }[];
  source: string;
  quantity: number | null;
  unit: string | null;
  product_id: number | null;
  reason: string;
  suggestion?: number;
  product?: Product;
  revision: number;
};
type Order = {
  id: number;
  status: string;
  raw: string;
  customer: string | null;
  lines: Line[];
  created: string;
  exports: string[];
};
type Summary = {
  id: number;
  customer: string | null;
  created: string;
  status: string;
  items: number;
  exportCount: number;
};
type Data = {
  counts: Record<string, number>;
  jobs: Record<string, number>;
  trend: Record<string, number>;
  today: number;
  unmatched: number;
  total: number;
  recent: Summary[];
  direct: boolean;
  role: string;
  business: string;
  provider: string;

  demo: boolean;
};
const api = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";
let session: Record<string, string> = {};

async function request(
  path: string,
  body?: unknown,
  method = body ? "POST" : "GET",
  signal?: AbortSignal,
) {
  const options: RequestInit = {
    method,
    headers: {
      "Content-Type": "application/json",
      ...session,
      ...(method === "POST" && path === "/orders"
        ? { "Idempotency-Key": crypto.randomUUID() }
        : {}),
    },
    body: JSON.stringify(body),
    cache: "no-store",
    signal,
  };
  let r: Response;
  for (let attempt = 0; ; attempt++) {
    try {
      r = await fetch(api + path, options);
      break;
    } catch (error) {
      if (path !== "/orders" || method !== "POST" || attempt >= 3) throw error;
      await new Promise((resolve) =>
        setTimeout(resolve, 1000 * (0.5 + Math.random()) * 2 ** attempt),
      );
    }
  }
  if (r.status === 401 && path !== "/session") throw Error("Sign in required");
  if (!r.ok) {
    const d = (await r.json()).detail;
    throw Error(typeof d === "string" ? d : d?.[0]?.msg || "Request failed");
  }
  return path.endsWith("excel") || path.endsWith("tally-xml") || path.endsWith("confirmation-pdf") ? r.blob() : r.json();
}
const ref = (id: number) => "OP-" + String(id).padStart(4, "0");
const date = (s: string) =>
  new Date(s).toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
const pages = [
  "Dashboard",
  "New order",
  "Product catalogue",
  "Order history",
  "Settings",
  "Order review",
  "Customers",
  "Analytics & Health",
  "Onboarding",
  "Quotations",
  "Booklet Studio",
];
const icons = [LayoutDashboard, SquarePlus, Boxes, History, Settings];
const statuses = ["Approved", "Pending", "Rejected"];
const colors = ["#2864ed", "#f6b443", "#ed7280"];
function Badge({ status }: { status: string }) {
  return <span className={"badge " + status}>{status}</span>;
}
function Trends({ data }: { data: Data }) {
  const [days, set] = useState(14);
  const dates = Array.from({ length: days }, (_, i) => {
    const d = new Date();
    d.setDate(d.getDate() - days + i + 1);
    return d;
  });
  const counts = dates.map(
    (d) =>
      data.trend[new Date(d.getTime() + 19800000).toISOString().slice(0, 10)] ??
      0,
  );
  const step = Math.max(1, Math.ceil(Math.max(...counts) / 4));
  const points = counts.map((n, i) => [
    30 + (i * 548) / (days - 1),
    156 - (n * 34) / step,
  ]);

  const breakdown = statuses.map((s, i) => {
    const count = data.counts[s] ?? 0;
    const start =
      (statuses.slice(0, i).reduce((sum, k) => sum + (data.counts[k] ?? 0), 0) /
        (data.total || 1)) *
      360;
    const angle = start + (count / (data.total || 1)) * 360;
    return {
      s,
      count,
      segment: colors[i] + " " + start + "deg " + angle + "deg",
    };
  });
  return (
    <div className="charts">
      <section>
        <div className="bar">
          <h2>Order volume</h2>
          <select value={days} onChange={(e) => set(+e.target.value)}>
            {[7, 14, 30].map((d) => (
              <option key={d} value={d}>
                Last {d} days
              </option>
            ))}
          </select>
        </div>
        <svg
          className="w-full h-52"
          viewBox="0 0 600 190"
          role="img"
          aria-label="Daily orders received"
        >
          <defs>
            <linearGradient id="fill" x2="0" y2="1">
              <stop stopColor="#3374ff" stopOpacity=".22" />
              <stop offset="1" stopColor="#3374ff" stopOpacity=".01" />
            </linearGradient>
          </defs>
          {[0, 1, 2, 3, 4].map((i) => (
            <g key={i}>
              <text x="4" y={160 - i * 34}>
                {i * step}
              </text>
              <path
                d={"M30 " + (156 - i * 34) + "h548"}
                stroke="#e2e8f0"
                strokeDasharray="4 4"
              />
            </g>
          ))}
          <path
            d={"M30 156 L" + points.join(" L") + " L578 156Z"}
            fill="url(#fill)"
          />
          <polyline
            points={points.join(" ")}
            stroke="#2864ed"
            fill="none"
            strokeWidth="3"
            strokeLinejoin="round"
          />
          {points.map(([x, y], i) => (
            <g key={i}>
              <circle
                cx={x}
                cy={y}
                r="4"
                fill="white"
                stroke="#2864ed"
                strokeWidth="2"
              >
                <title>
                  {date(dates[i].toISOString())} · {counts[i]} orders
                </title>
              </circle>
              {i % Math.ceil(days / 7) === 0 && (
                <text x={x} textAnchor="middle" y="183">
                  {dates[i].toLocaleDateString("en-IN", {
                    day: "numeric",
                    month: "short",
                  })}
                </text>
              )}
            </g>
          ))}
        </svg>
      </section>
      <section>
        <h2>Order status</h2>
        <div className="flex items-center justify-around gap-5 flex-wrap py-10">
          <div
            className="ringChart"
            style={{
              background: data.total
                ? "conic-gradient(" +
                  breakdown.map((b) => b.segment).join(",") +
                  ")"
                : "#edf1f7",
            }}
          >
            <div>
              <strong>{data.total}</strong>Total orders
            </div>
          </div>
          <div className="grow">
            {breakdown.map(({ s, count }, i) => (
              <div key={s} className="flex items-center gap-2 my-4">
                <i
                  className="size-2.5 rounded-full"
                  style={{ background: colors[i] }}
                />
                {s}
                <b className="ml-auto">{count}</b>
              </div>
            ))}
          </div>
        </div>
      </section>
    </div>
  );
}
function Suggest({ source }: { source: string }) {
  const [message, show] = useState("");
  const [job, track] = useState("");
  const [busy, lock] = useState(false);
  const [key] = useState(() => crypto.randomUUID());
  useEffect(() => {
    if (!job) return;
    let active = true;
    let timer: ReturnType<typeof setTimeout>;
    async function poll() {
      try {
        const result = await request("/jobs/" + job);
        if (!active) return;
        show(result.status);
        if (["Queued", "Processing"].includes(result.status)) {
          timer = setTimeout(poll, 1500);
          return;
        }
        if (result.suggestion) {
          const match = (await request("/products?ids=" + result.suggestion))
            .items[0];
          if (active)
            show(
              match
                ? "AI suggestion: " +
                    match.name +
                    " (" +
                    match.sku +
                    "). Verify and select manually."
                : "Product no longer available",
            );
        } else if (result.status === "Completed") show("No suggestion");
      } catch {
        if (active) show("Cannot check job. Retry to reconnect.");
      } finally {
        if (active) lock(false);
      }
    }
    void poll();
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [job]);
  return (
    <div>
      <button
        className="link"
        disabled={busy || message === "Queued" || message === "Processing"}
        onClick={async () => {
          if (
            !confirm(
              "Send this description and up to eight product names to the configured AI provider for a suggestion?",
            )
          )
            return;
          lock(true);
          track("");
          try {
            const r = await fetch(api + "/ai/suggest", {
              method: "POST",
              headers: {
                ...session,
                "Content-Type": "application/json",
                "Idempotency-Key": key,
              },
              body: JSON.stringify({ source, consent: true }),
            });
            const result = await r.json();
            if (!r.ok)
              throw Error(
                typeof result.detail === "string"
                  ? result.detail
                  : "Could not request suggestion",
              );
            track(result.id);
          } catch (e) {
            show((e as Error).message);
            lock(false);
          }
        }}
      >
        Ask AI
      </button>
      <p aria-live="polite">{message}</p>
    </div>
  );
}
const extensions: Record<string, string> = {
  "image/png": ".png",
  "image/jpeg": ".jpg",
  "application/pdf": ".pdf",
  "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": ".xlsx",
};
function Files({
  direct,
  id,
  owner,
  viewer,
}: {
  direct: boolean;
  id: number;
  owner: boolean;
  viewer: boolean;
}) {
  const url = "/orders/" + id + "/files";
  const [preview, view] = useState<{ url: string; mime: string } | null>(null);
  const [zoom, setZoom] = useState(1);
  const [rot, setRot] = useState(0);
  useEffect(
    () => () => {
      if (preview) URL.revokeObjectURL(preview.url);
    },
    [preview],
  );
  const [files, setFiles] = useState<
    { id: string; mime: string; created: string }[]
  >([]);
  const [error, fail] = useState("");
  const [busy, lock] = useState(false);
  useEffect(() => {
    let active = true;
    request(url)
      .then((rows) => {
        if (active) setFiles(rows);
      })
      .catch((e) => fail(e.message));
    return () => {
      active = false;
    };
  }, [url]);
  async function act(path: string, method: string, file?: File) {
    lock(true);
    fail("");
    try {
      if (direct && file) {
        const { url: put, ticket } = await request(
          "/orders/" + id + "/upload",
          { mime: file.type, size: file.size },
        );
        const sent = await fetch(put, {
          method: "PUT",
          headers: { "Content-Type": file.type, "x-upsert": "false" },
          body: file,
          credentials: "omit",
          referrerPolicy: "no-referrer",
        });
        if (!sent.ok) throw Error("Storage rejected upload");
        await request("/uploads/" + ticket + "/complete", {});
        setFiles(await request(url));
        return;
      }
      const r = await fetch(api + path, {
        headers: session,
        method,
        body: file,
      });
      if (!r.ok) throw Error((await r.json()).detail);
      if (method === "GET") {
        const a = document.createElement("a");
        a.href = URL.createObjectURL(await r.blob());
        a.download =
          "order-" +
          id +
          (extensions[r.headers.get("Content-Type") || ""] || ".bin");
        a.click();
        setTimeout(() => URL.revokeObjectURL(a.href), 30000);
      } else setFiles(await request(url));
    } catch (e) {
      fail((e as Error).message);
    } finally {
      lock(false);
    }
  }
  return (
    <fieldset
      disabled={busy}
      className="mt-5 border-t border-slate-200 pt-4 grid gap-2"
    >
      <b>Private attachments</b>
      {preview && (
        <div className="grid gap-2">
          {preview.mime.startsWith("image/") ? (
            <>
              <div className="bar">
                <button className="link" type="button" onClick={() => setZoom((z) => Math.max(0.5, z - 0.25))}>
                  Zoom -
                </button>
                <button className="link" type="button" onClick={() => setZoom(1)}>
                  {Math.round(zoom * 100)}%
                </button>
                <button className="link" type="button" onClick={() => setZoom((z) => Math.min(2.5, z + 0.25))}>
                  Zoom +
                </button>
                <button className="link" type="button" onClick={() => setRot((r) => (r + 90) % 360)}>
                  Rotate 90°
                </button>
              </div>
              <div className="overflow-auto max-h-80 border border-slate-200 rounded p-2 bg-slate-50">
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img
                  src={preview.url}
                  alt="Attachment preview"
                  style={{
                    transform: `scale(${zoom}) rotate(${rot}deg)`,
                    transformOrigin: "top left",
                  }}
                  className="max-w-full"
                />
              </div>
            </>
          ) : (
            <object
              data={preview.url}
              aria-label="Attachment preview"
              className="w-full h-64"
            >
              Use download to open
            </object>
          )}
          <button className="link" type="button" onClick={() => { view(null); setZoom(1); setRot(0); }}>
            Close preview
          </button>
        </div>
      )}
      {!viewer && (
        <label>
          JPEG, PNG, plain PDF or values-only XLSX up to 5 MiB
          <input
            type="file"
            accept={Object.keys(extensions).join(",")}
            onChange={(e) => {
              const file = e.target.files?.[0];
              if (file) act(url, "POST", file);
              e.target.value = "";
            }}
          />
        </label>
      )}
      {files.map((f, i) => (
        <div className="bar" key={f.id}>
          <button className="link" onClick={() => act("/files/" + f.id, "GET")}>
            File {i + 1}
            {extensions[f.mime]} - {date(f.created)}
          </button>
          {f.mime !==
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" && (
            <button
              className="link"
              onClick={async () => {
                try {
                  const r = await fetch(api + "/files/" + f.id, {
                    headers: session,
                  });
                  if (!r.ok) throw Error("Preview unavailable");
                  view({ url: URL.createObjectURL(await r.blob()), mime: f.mime });
                } catch (e) {
                  fail((e as Error).message);
                }
              }}
            >
              Preview
            </button>
          )}
          {owner && (
            <button
              aria-label="Delete attachment"
              onClick={() =>
                confirm("Permanently delete this attachment?") &&
                act("/files/" + f.id, "DELETE")
              }
            >
              <Trash2 />
            </button>
          )}
        </div>
      ))}
      {error && <p role="alert">{error}</p>}
    </fieldset>
  );
}
export default function Page() {
  const router = useRouter();
  const [page, setPage] = useState(0),
    [menu, toggle] = useState(false),
    [data, set] = useState<Data>(),
    [error, fail] = useState(""),
    [login, showLogin] = useState(false),
    [busy, lock] = useState(false),
    [q, search] = useState(""),
    [filter, select] = useState(""),
    [editing, edit] = useState<Partial<Product>>(),
    [collapsed, setCollapsed] = useState(false),
    [dark, setDark] = useState(false),
    [cmdOpen, setCmdOpen] = useState(false),
    [helpOpen, setHelpOpen] = useState(false),
    [hideSource, setHideSource] = useState(false),
    [analytics, setAnalytics] = useState<{
      verified_value: number;
      partial_value_orders: number;
      needs_attention: {
        missing_qty: number;
        unmatched: number;
        conflicts: number;
        incomplete_pricing: number;
      };
      top_products: { name: string; count: number }[];
      top_customers: { name: string; count: number }[];
      by_source: Record<string, number>;
      exports_total?: number;
      attention_orders?: {
        id: number;
        customer: string;
        source: string;
        created: string;
        issue: string;
        value: number | null;
      }[];
    }>(),
    [bizProfile, setBizProfile] = useState<{ legal_name?: string } | null>(null),
    [issueFilter, setIssueFilter] = useState(""),
    [catHealth, setCatHealth] = useState<{
      total_products: number;
      missing_prices: number;
      missing_units: number;
      missing_brands: number;
    }>(),
    [customerList, setCustomerList] = useState<{ id: number; name: string }[]>([]),
    [draftCustomer, setDraftCustomer] = useState(""),
    [draftRaw, setDraftRaw] = useState(""),
    [dupMatches, setDupMatches] = useState<
      { id: number; created: string; status: string; similarity: number; raw: string }[]
    >([]),
    [dragActive, setDragActive] = useState(false),
    [pilotOpen, setPilotOpen] = useState(false),
    [walkthrough, setWalkthrough] = useState<{
      title: string;
      steps: { page: number; text: string }[];
      index: number;
    } | null>(null),
    [compactDensity, setCompactDensity] = useState(false),
    [order, open] = useState<Order>(),
    [lines, update] = useState<Line[]>([]);
  useEffect(() => {
    try {
      const token = sessionStorage.getItem("op_token");
      const bid = sessionStorage.getItem("op_bid");
      if (token && bid) {
        session = { Authorization: "Bearer " + token, "X-Business-ID": bid };
      }
    } catch {}
    request("/dashboard")
      .then(set)
      .catch((e) => {
        showLogin(e.message === "Sign in required");
        fail(e.message);
      });
  }, []);
  const [importing, toggleImport] = useState(false);
  const [history, list] = useState<{
    items: Summary[];
    more: boolean;
    counts: Record<string, number>;
  }>();
  const [sort, sortBy] = useState("newest");
  const [revision, invalidate] = useState(0);
  const [offset, skip] = useState(0);
  const [results, found] = useState<{
    items: Product[];
    brands: string[];
    more: boolean;
  }>();
  const [pilotBrand, setPilotBrand] = useState("");
  const [focusedLine, focusLine] = useState<number | null>(null);
  const [onlyMissing, filterMissing] = useState(false);
  const [productsLoading, setProductsLoading] = useState(false);
  const [productsError, setProductsError] = useState("");
  const [ordersLoading, setOrdersLoading] = useState(false);
  const [ordersError, setOrdersError] = useState("");
  const [lookup, find] = useState("");
  const [linked, link] = useState<Product[]>([]);
  const [choices, options] = useState<Product[]>([]);
  const ids = lines
    .flatMap((l) => [l.product_id, l.suggestion])
    .filter(Boolean)
    .join(",");
  useEffect(() => {
    if (!data || (page !== 2 && page !== 5)) return;
    let active = true;
    const controller = new AbortController();
    const search = page === 2 ? q : lookup;
    const loadTimer = setTimeout(() => {
      if (active && page === 2) {
        setProductsLoading(true);
        setProductsError("");
      }
    }, 0);
    const timer = setTimeout(() => {
      request(
        "/products?" +
          new URLSearchParams({
            q: search,
            brand: page === 2 ? filter : "",
            offset: String(page === 2 ? offset : 0),
          }),
        undefined,
        "GET",
        controller.signal,
      )
        .then((r) => {
          if (active) {
            if (page === 2) {
              found(r);
              setProductsLoading(false);
            } else {
              options(r.items);
            }
          }
        })
        .catch((e) => {
          if (active && e.name !== "AbortError") {
            if (page === 2) {
              setProductsError(e.message);
              setProductsLoading(false);
            } else {
              fail(e.message);
            }
          }
        });
    }, 200);
    return () => {
      active = false;
      controller.abort();
      clearTimeout(loadTimer);
      clearTimeout(timer);
    };
  }, [page, data, q, filter, offset, lookup, revision]);
  useEffect(() => {
    if (!ids || page !== 5) return;
    let active = true;
    request("/products?ids=" + ids)
      .then((r) => {
        if (active) link(r.items);
      })
      .catch((e) => {
        if (active) fail(e.message);
      });
    return () => {
      active = false;
    };
  }, [page, ids, data, revision]);
  useEffect(() => {
    if (page !== 3) return;
    let active = true;
    const controller = new AbortController();
    const loadTimer = setTimeout(() => {
      if (active) {
        setOrdersLoading(true);
        setOrdersError("");
      }
    }, 0);
    const timer = setTimeout(
      () =>
        request(
          "/orders?" +
            new URLSearchParams({
              q,
              status: filter,
              issue: issueFilter,
              sort,
              offset: String(offset),
            }),
          undefined,
          "GET",
          controller.signal,
        )
          .then((r) => {
            if (active) {
              list(r);
              setOrdersLoading(false);
            }
          })
          .catch((e) => {
            if (active && e.name !== "AbortError") {
              setOrdersError(e.message);
              setOrdersLoading(false);
            }
          }),
      200,
    );
    return () => {
      active = false;
      controller.abort();
      clearTimeout(loadTimer);
      clearTimeout(timer);
    };
  }, [page, q, filter, issueFilter, sort, offset, revision]);
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setCmdOpen((v) => !v);
      } else if (e.key === "?" && !["INPUT", "TEXTAREA", "SELECT"].includes((e.target as HTMLElement)?.tagName)) {
        e.preventDefault();
        setHelpOpen((v) => !v);
      } else if (e.key === "Escape") {
        setCmdOpen(false);
        setHelpOpen(false);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);
  useEffect(() => {
    document.documentElement.classList.toggle("dark", dark);
  }, [dark]);
  useEffect(() => {
    try {
      const saved = localStorage.getItem("orderpilot_draft_v1");
      if (saved) {
        const parsed = JSON.parse(saved);
        if (parsed.customer) setDraftCustomer(parsed.customer);
        if (parsed.raw) setDraftRaw(parsed.raw);
      }
    } catch {}
  }, []);
  useEffect(() => {
    try {
      if (draftCustomer || draftRaw) {
        localStorage.setItem(
          "orderpilot_draft_v1",
          JSON.stringify({ customer: draftCustomer, raw: draftRaw }),
        );
      } else {
        localStorage.removeItem("orderpilot_draft_v1");
      }
    } catch {}
  }, [draftCustomer, draftRaw]);
  useEffect(() => {
    if (!data) return;
    request("/analytics/summary").then(setAnalytics).catch(() => {});
    request("/catalogue/health").then(setCatHealth).catch(() => {});
    request("/customers?limit=100").then(setCustomerList).catch(() => {});
    request("/business-profile").then(setBizProfile).catch(() => {});
  }, [data, revision]);
  function extractFile(file: File, customerName = draftCustomer) {
    run(async () => {
      const params = new URLSearchParams({ filename: file.name || "pasted.png" });
      if (customerName.trim()) params.set("customer", customerName.trim());
      const r = await fetch(api + "/orders/extract?" + params.toString(), {
        method: "POST",
        headers: {
          "Content-Type":
            file.type ||
            (file.name.endsWith(".csv") ? "text/csv" : "application/octet-stream"),
          ...session,
          "Idempotency-Key": crypto.randomUUID(),
        },
        body: file,
      });
      if (!r.ok) {
        const d = await r.json().catch(() => ({}));
        throw Error(typeof d.detail === "string" ? d.detail : "Extraction failed");
      }
      const payload = (await r.json()) as { id: number };
      return payload.id;
    }, (id) => showOrder(id));
  }
  function go(n: number) {
    if (n === 0)
      request("/dashboard")
        .then(set)
        .catch((e) => fail(e.message));
    toggle(false);
    edit(undefined);
    fail("");
    window.scrollTo(0, 0);
    if (n === page) {
      return;
    }
    skip(0);
    find("");
    link([]);
    options([]);
    setPilotBrand("");
    setPage(n);
    search("");
    select("");
    setIssueFilter("");
  }
  function review(o: Order) {
    focusLine(null);
    filterMissing(false);
    open(o);
    update(o.lines);
    go(5);
  }
  async function showOrder(id: number) {
    try {
      review(await request("/orders/" + id));
    } catch (e) {
      fail((e as Error).message);
    }
  }
  async function run(
    action: () => Promise<unknown>,
    next: (id: number) => unknown = () => {},
  ) {
    lock(true);
    fail("");
    try {
      const id = await action();
      invalidate((x) => x + 1);
      await next(Number(id));
    } catch (e) {
      fail((e as Error).message);
      window.scrollTo(0, 0);
    } finally {
      lock(false);
    }
  }
  if (!data && error && !login)
    return (
      <main>Cannot load workspace. Check the FastAPI address and reload.</main>
    );
  if (!data && error)
    return (
      <main>
        <section className="max-w-md mx-auto">
          <h1>OrderPilot AI</h1>
          <p>{error}</p>
          <form
            className="grid gap-4 mt-6"
            onSubmit={async (e) => {
              e.preventDefault();
              const form = new FormData(e.currentTarget);
              try {
                const { token } = await request("/session", {
                  email: form.get("email"),
                  password: form.get("password"),
                });
                session = {
                  Authorization: "Bearer " + token,
                  "X-Business-ID": String(form.get("business")),
                };
                set(await request("/dashboard"));
                fail("");
              } catch (err) {
                session = {};
                fail((err as Error).message);
              }
            }}
          >
            <label>
              Business ID
              <input name="business" type="number" required min="1" />
            </label>
            <label>
              Email
              <input name="email" type="email" required />
            </label>
            <label>
              Password
              <input name="password" type="password" required />
            </label>
            <Button>Sign in</Button>
          </form>
        </section>
      </main>
    );
  if (!data)
    return (
      <div className="min-h-screen bg-[#F7F8FA] p-6 sm:p-10 max-w-6xl mx-auto grid gap-6" role="status" aria-label="Loading workspace">
        <OrderPilotLoader label="Opening workspace…" />
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="h-24 bg-white border border-slate-200 rounded-xl p-4 grid gap-2">
              <div className="h-3 w-20 bg-slate-200 rounded animate-pulse" />
              <div className="h-7 w-24 bg-slate-200 rounded animate-pulse" />
            </div>
          ))}
        </div>
        <div className="h-64 bg-white border border-slate-200 rounded-xl animate-pulse" />
      </div>
    );
  const { demo } = data;
  const products = results?.items ?? [];
  const selection = [
    ...new Map(
      [...products, ...choices, ...linked].map((p) => [p.id, p]),
    ).values(),
  ];
  const product = (id?: number | null) => selection.find((p) => p.id === id);
  const unmatched = (l: Line) => !product(l.product_id);
  const unresolved = (l: Line) => unmatched(l) || !l.quantity || l.quantity <= 0 || !l.unit?.trim() || !l.source.trim();
  const source = focusedLine == null ? "" : lines[focusedLine]?.source.trim();
  const sourceStart = source && order ? order.raw.indexOf(source) : -1;
  function moveIssue(direction: number) {
    const issues = Array.from(document.querySelectorAll<HTMLElement>("[data-issue]"));
    if (!issues.length) return;
    const current = issues.findIndex(el => Number(el.dataset.item) === focusedLine);
    const next = current < 0 ? (direction > 0 ? 0 : issues.length-1) : (current + direction + issues.length) % issues.length;
    issues[next].scrollIntoView({block:"center"});
    issues[next].querySelector("input")?.focus({preventScroll:true});
    focusLine(Number(issues[next].dataset.item));
  }
  const catalogue = products;
  const shown = history?.items ?? [];
  function tools(options: string[], placeholder: string) {
    return (
      <div className="flex gap-3 mb-5">
        <label className="relative grow">
          <Search size={16} className="absolute left-3 top-3 text-slate-400" />
          <input
            style={{ paddingLeft: 36 }}
            placeholder={placeholder}
            value={q}
            onChange={(e) => {
              skip(0);
              search(e.target.value);
            }}
          />
        </label>
        <select
          value={filter}
          onChange={(e) => {
            skip(0);
            select(e.target.value);
          }}
        >
          <option value="">All {page === 2 ? "brands" : "statuses"}</option>
          {options.map((s) => (
            <option key={s}>{s}</option>
          ))}
        </select>
      </div>
    );
  }
  function table(
    headers: string[],
    rows: React.ReactNode[],
    loadingFlag = false,
    errorMsg = "",
    onRetry?: () => void,
  ) {
    if (loadingFlag && !rows.length) {
      return (
        <div className="p-8 flex justify-center">
          <OrderPilotLoader label="Loading records…" />
        </div>
      );
    }
    if (errorMsg && !rows.length) {
      return (
        <div role="alert" className="p-6 text-center grid gap-3 justify-items-center">
          <p className="text-[#C73535] text-sm">{errorMsg}</p>
          {onRetry && (
            <Button type="button" variant="outline" onClick={onRetry}>
              Retry
            </Button>
          )}
        </div>
      );
    }
    return (
      <div className="overflow-auto -mx-5">
        {loadingFlag && <p role="status" className="px-5 py-2">Refreshing records...</p>}
        {errorMsg && <div role="alert" className="px-5 py-2">{errorMsg} Showing previous results. <button className="link" onClick={onRetry}>Retry</button></div>}
        <table>
          <thead>
            <tr>
              {headers.map((s) => (
                <th key={s}>{s}</th>
              ))}
            </tr>
          </thead>
          <tbody>{rows}</tbody>
        </table>
        {!rows.length && (
          <div className="p-8 text-center grid gap-2 justify-items-center">
            <b className="text-sm text-[#101828]">
              {q || filter || issueFilter
                ? "No matching records"
                : page === 2
                  ? "Let's build your product catalogue."
                  : "No orders yet."}
            </b>
            <p className="text-xs text-[#526071]">
              {q || filter || issueFilter
                ? "Try clearing your search or status filter."
                : page === 2
                  ? "Import an Excel or CSV sheet, or add your first product."
                  : "Paste a customer message or upload a file to create your first order."}
            </p>
          </div>
        )}
      </div>
    );
  }
  const owner = data.role === "owner",
    viewer = data.role === "viewer";
  const frozen = viewer || order?.status !== "Pending";
  function amount(l: Line) {
    const p = order?.status === "Pending" ? product(l.product_id) : l.product;
    if (
      !p ||
      p.price == null ||
      !l.quantity ||
      l.quantity <= 0 ||
      !l.unit ||
      p.unit?.toLowerCase() !== l.unit.toLowerCase()
    )
      return null;
    const [whole, fraction = ""] = String(l.quantity).split(".");
    if (!/^\d+$/.test(whole) || !/^(?:\d*)$/.test(fraction)) return null;
    const scale = 10n ** BigInt(fraction.length);
    return (
      (BigInt(whole + fraction) * BigInt(Math.round(p.price * 100)) +
        scale / 2n) /
      scale
    );
  }
  const currency = (n: bigint) =>
    "₹" +
    (n / 100n).toLocaleString("en-IN") +
    "." +
    String(n % 100n).padStart(2, "0");
  const amounts = lines.map(amount);
  function patch(i: number, change: Partial<Line>) {
    update(lines.map((l, j) => (i === j ? { ...l, ...change } : l)));
  }
  function submit(status: string) {
    if (!order) return;
    run(
      () =>
        request(
          "/orders/" + order.id,
          {
            revision: order.lines[0].revision,
            status,
            lines: lines.map(({ source, quantity, unit, product_id }) => ({
              source,
              quantity,
              unit,
              product_id,
              expected: product(product_id),
            })),
          },
          "PUT",
        ),
      () => showOrder(order.id),
    );
  }
  return (
    <div className="op-workspace">
      <CommandPalette
        open={cmdOpen}
        onClose={() => setCmdOpen(false)}
        onNavigate={(p, f) => {
          go(p);
          if (f !== undefined) select(f);
        }}
        onOpenOrder={showOrder}
        request={request}
      />
      <ShortcutHelpModal open={helpOpen} onClose={() => setHelpOpen(false)} />
      <PilotPanel
        open={pilotOpen}
        onClose={() => setPilotOpen(false)}
        page={page}
        orderId={page === 5 && order ? order.id : undefined}
        request={request}
        onAction={(a: PilotAction) => {
          if (a.type === "navigate" && a.page !== undefined) {
            go(a.page);
            setPilotBrand(a.brand || "");
            if (a.filter !== undefined) select(a.filter);
          } else if (a.type === "open_order" && a.order_id) {
            showOrder(a.order_id);
          } else if (a.type === "filter_unmatched") {
            filterMissing(true);
          } else if (a.type === "walkthrough" && a.walkthrough) {
            setWalkthrough({
              title: a.walkthrough.title,
              steps: a.walkthrough.steps,
              index: 0,
            });
            go(a.walkthrough.steps[0].page);
          } else if (a.type === "clarify") {
            setPilotOpen(false);
            window.scrollTo({ top: document.body.scrollHeight, behavior: "smooth" });
          }
        }}
      />
      <header>
        <button aria-label="Menu" onClick={() => toggle(!menu)}>
          <Menu />
        </button>
        OrderPilot
      </header>
      <aside className={`${menu ? "show" : ""} ${collapsed ? "collapsed" : ""}`}>
        <div className="logo">
          <OrderPilotMark size={24} variant="brand" />
          <span className="logo-text">OrderPilot</span>
          <button
            type="button"
            className="ml-auto hidden lg:inline-flex text-[#526071] hover:text-[#101828]"
            aria-label="Toggle sidebar"
            onClick={() => setCollapsed(!collapsed)}
          >
            {collapsed ? <PanelLeftOpen size={16} /> : <PanelLeftClose size={16} />}
          </button>
          <button className="ml-auto lg:hidden" onClick={() => toggle(false)}>
            <X />
          </button>
        </div>
        <div className="nav-label mx-1 mb-2 px-2.5 py-2 rounded-lg bg-white/80 border border-[#E2E6EC] flex items-center gap-2.5">
          <span className="w-6 h-6 rounded-md bg-[#EEF3FF] text-[#245BFF] text-xs font-bold inline-flex items-center justify-center shrink-0">
            {(bizProfile?.legal_name || data.business || "OP").slice(0, 2).toUpperCase()}
          </span>
          <div className="min-w-0">
            <div className="text-xs font-semibold op-ink text-[#101828] truncate">
              {demo ? "Demo workspace" : bizProfile?.legal_name || data.business}
            </div>
            <div className="text-[11px] text-[#526071]">
              {demo ? "Sample data" : data.role}
            </div>
          </div>
        </div>
        <small>Workspace</small>
        <button className={page === 0 ? "active" : ""} onClick={() => go(0)}>
          <LayoutDashboard size={16} />
          <span className="nav-label">Overview</span>
        </button>
        <button className={(page === 3 && filter !== "Pending") || page === 5 ? "active" : ""} onClick={() => go(3)}>
          <History size={16} />
          <span className="nav-label">Orders</span>
        </button>
        <button
          className={page === 3 && filter === "Pending" ? "active" : ""}
          onClick={() => {
            go(3);
            select("Pending");
          }}
        >
          <Clock3 size={16} />
          <span className="nav-label flex-1 text-left">Review queue</span>
          {(data.counts.Pending ?? 0) > 0 && (
            <span className="nav-label text-[11px] font-semibold px-1.5 py-0.5 rounded-md bg-amber-100 text-[#A85B00]">
              {data.counts.Pending}
            </span>
          )}
        </button>
        <button disabled={viewer} className={page === 1 ? "active" : ""} onClick={() => go(1)}>
          <SquarePlus size={16} />
          <span className="nav-label">New order</span>
        </button>
        <small>Business</small>
        <button className={page === 6 ? "active" : ""} onClick={() => go(6)}>
          <Users size={16} />
          <span className="nav-label">Customers</span>
        </button>
        <button className={page === 2 ? "active" : ""} onClick={() => go(2)}>
          <Boxes size={16} />
          <span className="nav-label">Products</span>
        </button>
        <button className={page === 9 ? "active" : ""} onClick={() => go(9)}>
          <FileText size={16} />
          <span className="nav-label">Quotations</span>
        </button>
        <button className={page === 10 ? "active" : ""} onClick={() => go(10)}>
          <BookOpen size={16} />
          <span className="nav-label">Booklets</span>
        </button>
        <small>Insights</small>
        <button className={page === 7 ? "active" : ""} onClick={() => go(7)}>
          <BarChart3 size={16} />
          <span className="nav-label">Analytics</span>
        </button>
        <div className="mt-auto border-t border-[#E2E6EC] pt-3 grid gap-0.5">
          <button type="button" className="flex items-center gap-2.5 px-2.5 py-1.5 rounded-lg text-[13.5px] font-medium hover:bg-black/5" onClick={() => setPilotOpen(!pilotOpen)}>
            <Compass size={16} />
            <span className="nav-label">Ask Pilot</span>
          </button>
          <Link href="/help" className="flex items-center gap-2.5 px-2.5 py-1.5 rounded-lg text-[13.5px] font-medium hover:bg-black/5">
            <HelpCircle size={16} />
            <span className="nav-label">Help</span>
          </Link>
          <button className={`flex items-center gap-2.5 px-2.5 py-1.5 rounded-lg text-[13.5px] font-medium hover:bg-black/5 ${page === 8 ? "active" : ""}`} onClick={() => go(8)}>
            <CheckSquare size={16} />
            <span className="nav-label">Setup checklist</span>
          </button>
          <button className={`flex items-center gap-2.5 px-2.5 py-1.5 rounded-lg text-[13.5px] font-medium hover:bg-black/5 ${page === 4 ? "active" : ""}`} onClick={() => go(4)}>
            <Settings size={16} />
            <span className="nav-label">Settings</span>
          </button>
          <div className="nav-label flex items-center justify-between text-xs px-2.5 pt-2">
            <Link href="/" className="text-[#526071] hover:text-[#101828]">
              Public site
            </Link>
            {!demo && (
              <button
                type="button"
                className="text-[#526071] hover:text-[#101828]"
                onClick={() => {
                  try {
                    sessionStorage.removeItem("op_token");
                    sessionStorage.removeItem("op_bid");
                  } catch {}
                  session = {};
                  router.push("/login");
                }}
              >
                Sign out
              </button>
            )}
          </div>
        </div>
      </aside>
      <main className={`${collapsed ? "collapsed" : ""} ${compactDensity ? "compact" : ""}`}>
        {/* Top Command Bar */}
        <div className="op-cmd-bar sticky top-0 z-10 bg-white/95 backdrop-blur border border-[#E2E6EC] rounded-xl px-4 py-2.5 mt-4 mb-6 flex items-center justify-between gap-3 flex-wrap">
          <div className="flex items-center gap-2.5">
            <span className="text-sm font-semibold op-ink text-[#101828]">
              {page === 5 && order ? `Orders / ${ref(order.id)}` : ["Overview", "New order", "Products", "Orders", "Settings", "Order review", "Customers", "Analytics", "Setup checklist", "Quotations", "Booklets"][page]}
            </span>
            {demo && (
              <span className="text-[11px] font-medium px-2 py-0.5 rounded-md bg-[#EEF3FF] text-[#245BFF]">
                Demo workspace
              </span>
            )}
          </div>
          <div className="flex items-center gap-2 flex-wrap">
            <button
              type="button"
              onClick={() => setCmdOpen(true)}
              className="op-action-pill inline-flex items-center gap-2 px-3 py-1.5 rounded-lg border border-[#E2E6EC] bg-[#F7F8FA] text-xs text-[#526071] hover:border-slate-300"
            >
              <Search size={13} />
              <span className="hidden sm:inline">Search or jump…</span>
              <kbd className="text-[10px] px-1.5 py-0.5 rounded bg-white border border-[#E2E6EC] text-slate-600">Ctrl+K</kbd>
            </button>
            <Button type="button" variant="outline" onClick={() => setPilotOpen(!pilotOpen)}>
              <Compass size={15} /> Ask Pilot
            </Button>
            <Button type="button" variant="outline" aria-label="Toggle theme" onClick={() => setDark(!dark)}>
              {dark ? <Sun size={15} /> : <Moon size={15} />}
            </Button>
            {page === 2 ? (
              <Button disabled={!owner} onClick={() => edit({})}>
                <Plus size={15} /> Add product
              </Button>
            ) : (
              page !== 1 &&
              page !== 5 && (
                <Button disabled={viewer} onClick={() => go(1)}>
                  <Plus size={15} /> New order
                </Button>
              )
            )}
          </div>
        </div>
        {walkthrough && (
          <div className="mb-4 p-3 rounded-xl border border-blue-200 bg-blue-50/70 flex flex-wrap items-center justify-between gap-3 text-sm">
            <div>
              <b className="text-blue-900">
                {walkthrough.title} · Step {walkthrough.index + 1} of {walkthrough.steps.length}
              </b>
              <p className="text-blue-800">{walkthrough.steps[walkthrough.index].text}</p>
            </div>
            <div className="flex gap-2">
              {walkthrough.index + 1 < walkthrough.steps.length ? (
                <Button
                  type="button"
                  disabled={
                    walkthrough.title.toLowerCase().includes("import") &&
                    walkthrough.index === 0 &&
                    !importing
                  }
                  onClick={() => {
                    const next = walkthrough.index + 1;
                    setWalkthrough({ ...walkthrough, index: next });
                    if (walkthrough.steps[next].page !== page) go(walkthrough.steps[next].page);
                  }}
                >
                  {walkthrough.title.toLowerCase().includes("import") &&
                  walkthrough.index === 0 &&
                  !importing
                    ? "Open 'Import catalogue' first"
                    : "Next step"}
                </Button>
              ) : (
                <Button
                  type="button"
                  disabled={walkthrough.title.toLowerCase().includes("import")}
                  onClick={() => setWalkthrough(null)}
                >
                  {walkthrough.title.toLowerCase().includes("import")
                    ? "Confirm import to finish"
                    : "Close guide"}
                </Button>
              )}
              <Button type="button" variant="outline" onClick={() => setWalkthrough(null)}>
                Skip
              </Button>
            </div>
          </div>
        )}
        {error && (
          <section role="alert" className="text-red-700 mb-4">
            {error}
          </section>
        )}
        <fieldset disabled={busy} className="grid min-w-0 gap-5">
          {page === 0 && (
            <>
              <div className="flex flex-wrap items-end justify-between gap-4">
                <div>
                  <h1 className="text-2xl font-bold tracking-tight text-[#101828]">
                    {bizProfile?.legal_name ? `Overview · ${bizProfile.legal_name}` : "Overview"}
                  </h1>
                  <p className="text-sm text-[#526071] mt-1">
                    {(data.counts.Pending ?? 0) > 0
                      ? `${data.counts.Pending} orders are waiting for your review.`
                      : "You're all caught up on pending reviews."}
                  </p>
                </div>
                <div className="flex gap-2">
                  {(data.counts.Pending ?? 0) > 0 && (
                    <Button
                      type="button"
                      variant="outline"
                      onClick={() => {
                        go(3);
                        select("Pending");
                      }}
                    >
                      Review pending ({data.counts.Pending})
                    </Button>
                  )}
                  <Button type="button" disabled={viewer} onClick={() => go(9)}>
                    Create quotation
                  </Button>
                </div>
              </div>

              <div className="bg-white border border-[#E2E6EC] rounded-xl grid grid-cols-2 lg:grid-cols-4 divide-y lg:divide-y-0 lg:divide-x divide-[#E2E6EC]">
                <button
                  type="button"
                  className="p-4 text-left hover:bg-[#F7F8FA] transition-colors"
                  onClick={() => go(3)}
                >
                  <div className="text-xs font-medium text-[#526071]">Orders today · Total {data.total}</div>
                  <div className="text-2xl font-semibold mt-1 op-ink text-[#101828]">{data.today}</div>
                </button>
                <button
                  type="button"
                  className="p-4 text-left hover:bg-[#F7F8FA] transition-colors"
                  onClick={() => {
                    go(3);
                    select("Pending");
                  }}
                >
                  <div className="text-xs font-medium text-[#526071]">Awaiting review</div>
                  <div className="text-2xl font-semibold mt-1 text-[#A85B00]">{data.counts.Pending ?? 0}</div>
                </button>
                <button
                  type="button"
                  className="p-4 text-left hover:bg-[#F7F8FA] transition-colors"
                  onClick={() => {
                    go(3);
                    select("Approved");
                  }}
                >
                  <div className="text-xs font-medium text-[#526071]">Approved orders</div>
                  <div className="text-2xl font-semibold mt-1 text-[#087A55]">{data.counts.Approved ?? 0}</div>
                </button>
                <button
                  type="button"
                  className="p-4 text-left hover:bg-[#F7F8FA] transition-colors"
                  onClick={() => go(7)}
                >
                  <div className="text-xs font-medium text-[#526071]">
                    Verified order value{analytics?.partial_value_orders ? " (Partial)" : ""}
                  </div>
                  <div className="text-2xl font-semibold mt-1 op-ink text-[#101828]">
                    ₹{(analytics?.verified_value ?? 0).toLocaleString("en-IN", { maximumFractionDigits: 0 })}
                  </div>
                </button>
              </div>

              {analytics && (
                <section className="grid gap-4">
                  <div className="bar">
                    <div>
                      <h2>Action centre</h2>
                      <p className="text-xs text-[#526071]">Prioritised blockers preventing order approval</p>
                    </div>
                    <button className="link text-xs" onClick={() => { go(3); select("Pending"); }}>
                      Open review queue <ArrowRight />
                    </button>
                  </div>

                  {/* Only show non-zero actionable blockers */}
                  <div className="flex flex-wrap gap-2 text-xs">
                    {analytics.needs_attention.unmatched > 0 && (
                      <button
                        type="button"
                        className="op-action-pill px-3 py-1.5 rounded-lg border border-[#E2E6EC] bg-[#F7F8FA] hover:border-[#245BFF] font-medium"
                        onClick={() => { go(3); select("Pending"); setIssueFilter("unmatched"); }}
                      >
                        {analytics.needs_attention.unmatched} products need matching → <span className="text-[#245BFF]">Match products</span>
                      </button>
                    )}
                    {analytics.needs_attention.missing_qty > 0 && (
                      <button
                        type="button"
                        className="op-action-pill px-3 py-1.5 rounded-lg border border-[#E2E6EC] bg-[#F7F8FA] hover:border-[#245BFF] font-medium"
                        onClick={() => { go(3); select("Pending"); setIssueFilter("missing_qty"); }}
                      >
                        {analytics.needs_attention.missing_qty} quantity needs confirmation → <span className="text-[#245BFF]">Confirm quantity</span>
                      </button>
                    )}
                    {analytics.needs_attention.conflicts > 0 && (
                      <button
                        type="button"
                        className="px-3 py-1.5 rounded-lg border border-red-200 bg-red-50/70 font-medium text-[#C73535]"
                        onClick={() => { go(3); select("Pending"); setIssueFilter("conflicts"); }}
                      >
                        {analytics.needs_attention.conflicts} spec conflicts
                      </button>
                    )}
                    {analytics.needs_attention.incomplete_pricing > 0 && (
                      <button
                        type="button"
                        className="op-action-pill px-3 py-1.5 rounded-lg border border-[#E2E6EC] bg-[#F7F8FA] hover:border-[#245BFF] font-medium"
                        onClick={() => { go(3); select("Pending"); setIssueFilter("incomplete_pricing"); }}
                      >
                        {analytics.needs_attention.incomplete_pricing} orders have incomplete pricing → <span className="text-[#245BFF]">Review prices</span>
                      </button>
                    )}
                    {(data.jobs.Failed ?? 0) > 0 && (
                      <span className="px-3 py-1.5 rounded-lg border border-red-200 bg-red-50 text-[#C73535] font-medium">
                        {data.jobs.Failed} failed jobs
                      </span>
                    )}
                  </div>

                  {(analytics.attention_orders?.length ?? 0) > 0 ? (
                    <div className="overflow-x-auto -mx-5">
                      <table>
                        <thead>
                          <tr>
                            <th>Customer</th>
                            <th>Order</th>
                            <th>Source</th>
                            <th>Issue</th>
                            <th>Value</th>
                            <th />
                          </tr>
                        </thead>
                        <tbody>
                          {analytics.attention_orders!.map((item) => {
                            const srcLabel =
                              item.source === "text"
                                ? "Pasted text"
                                : item.source === "csv" || item.source === "xlsx"
                                  ? "Spreadsheet"
                                  : item.source === "pdf"
                                    ? "PDF"
                                    : item.source === "image"
                                      ? "Image"
                                      : item.source;
                            return (
                              <tr key={item.id} onClick={() => showOrder(item.id)}>
                                <td className="font-semibold text-[#101828]">{item.customer}</td>
                                <td className="font-mono text-xs text-[#526071]">{ref(item.id)}</td>
                                <td className="text-xs text-[#526071]">{srcLabel}</td>
                                <td>
                                  <span className="inline-flex items-center rounded-md bg-amber-50 px-2 py-0.5 text-xs font-medium text-[#A85B00] border border-amber-200">
                                    {item.issue}
                                  </span>
                                </td>
                                <td className="text-xs font-mono">
                                  {item.value != null
                                    ? `₹${item.value.toLocaleString("en-IN", { maximumFractionDigits: 0 })}`
                                    : "—"}
                                </td>
                                <td className="text-right">
                                  <span className="link text-xs">Open</span>
                                </td>
                              </tr>
                            );
                          })}
                        </tbody>
                      </table>
                    </div>
                  ) : (
                    <div className="rounded-xl bg-emerald-50/60 border border-emerald-200 p-4 flex items-center justify-between text-sm">
                      <span className="inline-flex items-center gap-2 font-medium text-[#087A55]">
                        <OrderPilotMark size={20} variant="brand" /> You&apos;re all caught up. No orders waiting for review.
                      </span>
                      <Button type="button" variant="outline" onClick={() => go(1)}>
                        New order
                      </Button>
                    </div>
                  )}
                </section>
              )}
              <Trends data={data} />
            </>
          )}
          {(page === 0 || page === 3) && (
            <section className="pb-0">
              {page === 0 ? (
                <div className="bar mb-4">
                  <h2>Recent orders</h2>
                  <button className="link" onClick={() => go(3)}>
                    View all <ArrowRight />
                  </button>
                </div>
              ) : (
                <>
                  <div className="flex flex-wrap gap-2 mb-4 border-b border-slate-200 pb-3 text-sm">
                    {[
                      ["", "All orders"],
                      ["Pending", "Ready for review"],
                      ["Approved", "Approved"],
                      ["Rejected", "Rejected"],
                    ].map(([val, lbl]) => (
                      <button
                        key={lbl}
                        type="button"
                        onClick={() => {
                          skip(0);
                          select(val);
                        }}
                        className={`px-3 py-1.5 rounded-lg transition-colors ${
                          filter === val
                            ? "bg-blue-600 text-white font-medium"
                            : "text-slate-600 hover:bg-slate-100"
                        }`}
                      >
                        {lbl}
                      </button>
                    ))}
                  </div>
                  {tools(statuses, "Search orders or customers")}
                  <div className="bar mb-4">
                    <select
                      aria-label="Order sort"
                      value={sort}
                      onChange={(e) => {
                        sortBy(e.target.value);
                        skip(0);
                      }}
                    >
                      <option value="newest">Newest first</option>
                      <option value="oldest">Oldest first</option>
                    </select>
                    {history
                      ? Object.entries(history.counts).map(([k, v]) => (
                          <span key={k}>
                            {k} {v}
                          </span>
                        ))
                      : null}
                    <Button
                      disabled={!offset}
                      onClick={() => skip(offset - 25)}
                    >
                      Previous
                    </Button>
                    Page {offset / 25 + 1}
                    <Button
                      disabled={!history?.more}
                      onClick={() => skip(offset + 25)}
                    >
                      Next
                    </Button>
                  </div>
                </>
              )}
              {table(
                [
                  "Order ID",
                  "Customer",
                  "Date",
                  "Items",
                  "Status",
                  ...(page === 3 ? ["Exports"] : []),
                  "",
                ],
                (page === 0 ? data.recent : shown).map((o) => (
                  <tr
                    key={o.id}
                    onClick={() => showOrder(o.id)}
                    className="cursor-pointer"
                  >
                    <td>
                      <button className="link">{ref(o.id)}</button>
                    </td>
                    <td className="font-medium">{o.customer || "—"}</td>
                    <td>{date(o.created)}</td>
                    <td>{o.items}</td>
                    <td>
                      <Badge status={o.status} />
                    </td>
                    {page === 3 && <td>{o.exportCount}</td>}
                    <td>
                      <ChevronRight size={16} />
                    </td>
                  </tr>
                )),
                page === 3 && (ordersLoading || (!history && !ordersError)),
                page === 3 ? ordersError : "",
                () => invalidate((x) => x + 1),
              )}
            </section>
          )}
          {page === 1 && (
            <section
              onPaste={(e) => {
                const items = Array.from(e.clipboardData?.items || []);
                const img = items.find((it) => it.type.startsWith("image/"));
                if (img) {
                  const file = img.getAsFile();
                  if (file) {
                    e.preventDefault();
                    extractFile(file);
                  }
                }
              }}
            >
              {dupMatches.length > 0 && (
                <div className="mb-4 p-4 rounded-xl border border-amber-300 bg-amber-50 grid gap-2 text-sm">
                  <b className="text-amber-900 flex items-center gap-2">
                    <AlertTriangle size={16} /> Possible duplicate order detected
                  </b>
                  {dupMatches.map((d) => (
                    <div key={d.id} className="flex items-center justify-between gap-2">
                      <span>{ref(d.id)} ({d.status}, {d.similarity}% match): {d.raw}</span>
                      <button type="button" className="link" onClick={() => showOrder(d.id)}>
                        View previous order
                      </button>
                    </div>
                  ))}
                  <div className="flex gap-2 mt-1">
                    <Button
                      type="button"
                      onClick={() => {
                        const rawText = draftRaw;
                        const custText = draftCustomer;
                        setDupMatches([]);
                        run(
                          () =>
                            request("/orders", {
                              customer: custText || null,
                              raw: rawText,
                            }),
                          (id) => {
                            setDraftCustomer("");
                            setDraftRaw("");
                            showOrder(id);
                          },
                        );
                      }}
                    >
                      Continue as new order
                    </Button>
                    <Button type="button" variant="outline" onClick={() => setDupMatches([])}>
                      Cancel
                    </Button>
                  </div>
                </div>
              )}
              <form
                className="grid gap-5"
                onSubmit={async (e) => {
                  e.preventDefault();
                  const custVal = draftCustomer.trim() || null;
                  const rawVal = draftRaw;
                  try {
                    const dup = await request("/orders/check-duplicate", {
                      customer: custVal,
                      raw: rawVal,
                    });
                    if (dup.duplicates?.length) {
                      setDupMatches(dup.duplicates);
                      return;
                    }
                  } catch {}
                  run(
                    () =>
                      request("/orders", {
                        customer: custVal,
                        raw: rawVal,
                      }),
                    (id) => {
                      setDraftCustomer("");
                      setDraftRaw("");
                      showOrder(id);
                    },
                  );
                }}
              >
                <label>
                  Customer (optional)
                  <input
                    name="customer"
                    list="recent-customers"
                    value={draftCustomer}
                    onChange={(e) => setDraftCustomer(e.target.value)}
                    placeholder="Business or customer name"
                  />
                  <datalist id="recent-customers">
                    {customerList.map((c) => (
                      <option key={c.id} value={c.name} />
                    ))}
                  </datalist>
                </label>
                <label>
                  Original order (supports Hinglish, Devanagari, or Ctrl+V screenshot)
                  <textarea
                    required
                    name="raw"
                    maxLength={12000}
                    rows={8}
                    value={draftRaw}
                    onChange={(e) => setDraftRaw(e.target.value)}
                    placeholder="Bhai Havells 1.5 sqmm red wire 10 coil, Anchor 6A switch 4 dabbe"
                  />
                </label>
                <div className="bar">
                  <p>
                    Draft auto-saved locally. Separate products with commas or new lines.
                  </p>
                  {(draftCustomer || draftRaw) && (
                    <button
                      type="button"
                      className="link"
                      onClick={() => {
                        setDraftCustomer("");
                        setDraftRaw("");
                        setDupMatches([]);
                      }}
                    >
                      Clear draft
                    </button>
                  )}
                </div>
                <Button className="justify-self-start">
                  Read order <ArrowRight />
                </Button>
              </form>
              <div
                className={`mt-6 border-2 border-dashed rounded-xl p-6 grid gap-3 text-center ${
                  dragActive ? "border-blue-500 bg-blue-50/40" : "border-slate-300"
                }`}
                onDragOver={(e) => {
                  e.preventDefault();
                  setDragActive(true);
                }}
                onDragLeave={() => setDragActive(false)}
                onDrop={(e) => {
                  e.preventDefault();
                  setDragActive(false);
                  const file = e.dataTransfer.files?.[0];
                  if (file) extractFile(file);
                }}
              >
                <div className="flex justify-center text-blue-600">
                  <UploadCloud size={28} />
                </div>
                <b>Drag &amp; drop a purchase order, or Ctrl+V a screenshot</b>
                <p>
                  Supports WhatsApp screenshots (JPG, PNG), PDFs, Excel (XLSX) and CSV up to 5 MiB.
                </p>
                <label className="justify-self-center">
                  <input
                    type="file"
                    accept=".jpg,.jpeg,.png,.pdf,.xlsx,.csv,image/jpeg,image/png,application/pdf,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,text/csv"
                    capture="environment"
                    onChange={(e) => {
                      const file = e.target.files?.[0];
                      if (file) extractFile(file);
                      e.target.value = "";
                    }}
                  />
                </label>
              </div>
            </section>
          )}
          {page === 2 && (
            <>
              {owner && (
                <button
                  className={walkthrough && !importing ? "link ring-2 ring-blue-500 p-2" : "link"}
                  onClick={() => toggleImport(!importing)}
                >
                  {importing ? "Close import" : "Import catalogue"}
                </button>
              )}
              {owner && importing && (
                <Importer
                  api={api}
                  headers={session}
                  refresh={() => {
                    invalidate((x) => x + 1);
                    if (walkthrough?.title.toLowerCase().includes("import")) {
                      setWalkthrough(null);
                    }
                  }}
                />
              )}
              {editing && (
                <section>
                  <h2>{editing.id ? "Edit product" : "Add product"}</h2>
                  <form
                    key={editing.id || 0}
                    className="grid md:grid-cols-2 gap-4 mt-4"
                    onSubmit={(e) => {
                      e.preventDefault();
                      const f = new FormData(e.currentTarget);
                      if (
                        String(f.get("aliases") || "") !==
                          (editing.aliases || []).join(",") &&
                        !confirm("Approve these business alias changes?")
                      )
                        return;
                      run(
                        () =>
                          request(
                            "/products" +
                              (editing.id ? "?key=" + editing.id : ""),
                            {
                              version: editing.version,
                              sku: f.get("sku"),
                              barcode: f.get("barcode") || null,
                              name: f.get("name"),
                              brand: f.get("brand") || null,
                              unit: f.get("unit") || null,
                              price: f.get("price") || null,
                              aliases: String(f.get("aliases"))
                                .split(",")
                                .map((s) => s.trim())
                                .filter(Boolean),
                            },
                          ),
                        () => go(2),
                      );
                    }}
                  >
                    {(
                      [
                        "name",
                        "sku",
                        "barcode",
                        "brand",
                        "unit",
                        "price",
                        "aliases",
                      ] as const
                    ).map((k) => (
                      <label key={k} className="capitalize">
                        {k === "sku"
                          ? "SKU"
                          : k === "aliases"
                            ? "Approved aliases (comma separated)"
                            : k === "price"
                              ? "Price (₹)"
                              : k}
                        <input
                          name={k}
                          required={["name", "sku"].includes(k)}
                          defaultValue={editing[k]?.toString()}
                          type={k === "price" ? "number" : "text"}
                          step=".01"
                          min="0"
                        />
                      </label>
                    ))}
                    <div className="flex gap-3">
                      <Button>Save product</Button>
                      <Button
                        type="button"
                        variant="outline"
                        onClick={() => edit(undefined)}
                      >
                        Cancel
                      </Button>
                    </div>
                  </form>
                </section>
              )}
              <section>
                {tools(
                  [
                    ...(results?.brands ??
                      new Set(
                        products
                          .map((p) => p.brand)
                          .filter((s): s is string => !!s),
                      )),
                  ],
                  "Search name, SKU or alias",
                )}
                {(offset > 0 || results?.more) && (
                  <div className="bar mb-4">
                    <Button
                      disabled={!offset}
                      onClick={() => skip(offset - 25)}
                    >
                      Previous
                    </Button>
                    Page {offset / 25 + 1}
                    <Button
                      disabled={!results?.more}
                      onClick={() => skip(offset + 25)}
                    >
                      Next
                    </Button>
                  </div>
                )}
                {table(
                  ["SKU", "Product", "Brand", "Unit", "Price", "Actions"],
                  catalogue.map((p) => (
                    <tr key={p.id}>
                      <td>{p.sku}</td>
                      <td>
                        {p.name}
                        <p>{p.aliases.join(", ")}</p>
                      </td>
                      <td>{p.brand || "—"}</td>
                      <td>{p.unit || "—"}</td>
                      <td>{p.price === null ? "—" : "₹" + p.price}</td>
                      <td>
                        <button
                          disabled={!owner}
                          aria-label="Edit product"
                          onClick={() => {
                            edit(p);
                            window.scrollTo(0, 0);
                          }}
                        >
                          <Pencil />
                        </button>
                        <button
                          className="ml-4 text-red-600"
                          disabled={!owner}
                          aria-label="Delete product"
                          onClick={() => {
                            if (
                              confirm(
                                "Delete " +
                                  p.name +
                                  "? Pending orders may need rematching.",
                              )
                            )
                              run(
                                () =>
                                  request(
                                    "/products/" + p.id,
                                    undefined,
                                    "DELETE",
                                  ),
                                () => edit(undefined),
                              );
                          }}
                        >
                          <Trash2 />
                        </button>
                      </td>
                    </tr>
                  )),
                  productsLoading || (!results && !productsError),
                  productsError,
                  () => invalidate((x) => x + 1),
                )}
              </section>
            </>
          )}
          {page === 5 && order && (
            <>
              <div className="bar">
                <Badge status={order.status} />
                <button className="link" onClick={() => go(3)}>
                  Order history <ArrowRight />
                </button>
              </div>
              <section>
                <div className="bar">
                  <h2>
                    {lines.length} lines ·{" "}
                    {lines.filter((l) => l.product_id).length} matched
                  </h2>
                  <strong className="text-base">
                    {amounts.every((n) => n !== null)
                      ? "Catalogue value " +
                        currency(
                          amounts.reduce<bigint>(
                            (sum, n) => sum + (n ?? 0n),
                            0n,
                          ),
                        )
                      : "Value incomplete"}
                  </strong>
                </div>
                <p>
                  {lines.filter((l) => l.status === "Ambiguous").length}{" "}
                  ambiguous · {lines.filter((l) => !l.quantity).length} missing
                  quantity ·{" "}
                  {
                    lines.filter((l) => l.status === "Missing Specification")
                      .length
                  }{" "}
                  missing specifications ·{" "}
                  {
                    lines.filter(
                      (l) => l.status === "Conflicting Specification",
                    ).length
                  }{" "}
                  conflicting
                </p>
                <div className="bar mt-3">
                  {!frozen && (
                    <button
                      className="link"
                      onClick={() => filterMissing(!onlyMissing)}
                    >
                      {onlyMissing ? "Show all lines" : "Unresolved only"}
                    </button>
                  )}
                  <div className="flex gap-3">
                    <button
                      type="button"
                      className="link"
                      onClick={() => setHideSource(!hideSource)}
                    >
                      {hideSource ? "Show source" : "Hide source"}
                    </button>
                    {!frozen && lines.some(unresolved) && <>
                      <button type="button" className="link" onClick={() => moveIssue(-1)}>Previous issue</button>
                      <button type="button" className="link" onClick={() => moveIssue(1)}>Next issue</button>
                    </>}
                  </div>
                </div>
              </section>
              <div className={`grid gap-5 items-start ${hideSource ? "grid-cols-1" : "lg:grid-cols-[40%_1fr]"}`}>
                {!hideSource && (
                <section>
                  <h2>Original order</h2>
                  <p>
                    {ref(order.id)} · {order.customer || "Customer unspecified"}
                  </p>
                  {!frozen && (
                    <label>
                      Search catalogue for all rows
                      <input
                        placeholder="Name, SKU or alias"
                        value={lookup}
                        onChange={(e) => find(e.target.value)}
                      />
                    </label>
                  )}
                  <p className="my-3">{date(order.created)} · Rule-based</p>
                  <div className="whitespace-pre-wrap break-words leading-7">
                    {sourceStart >= 0 && source ? <>{order.raw.slice(0,sourceStart)}<mark>{source}</mark>{order.raw.slice(sourceStart+source.length)}</> : order.raw}
                  </div>
                  <Files
                    direct={data.direct}
                    key={order.id}
                    id={order.id}
                    viewer={viewer}
                    owner={owner}
                  />
                  {order.exports.map((t) => (
                    <p className="mt-3" key={t}>
                      Excel generated · {new Date(t).toLocaleString()}
                    </p>
                  ))}
                </section>
                )}
                <div className="grid gap-4 min-w-0">
                  {onlyMissing && !lines.some(unresolved) && (
                    <p>All lines have a selection.</p>
                  )}
                  {lines.map((l, i) => {
                    if (onlyMissing && !unresolved(l)) return null;
                    const p =
                      order.status !== "Pending"
                        ? l.product
                        : product(l.product_id);
                    const suggestion = product(l.suggestion);
                    const mismatch =
                      p?.unit &&
                      l.unit &&
                      p.unit.toLowerCase() !== l.unit.toLowerCase();
                    return (
                      <section
                        key={i}
                        data-item={i}
                        data-issue={unresolved(l) ? "yes" : undefined}
                        onFocusCapture={() => focusLine(i)}
                        style={focusedLine === i ? {outline:"2px solid #245BFF"} : undefined}
                        onKeyDown={(e) => {
                          if (
                            e.altKey &&
                            ["ArrowDown", "ArrowUp"].includes(e.key)
                          ) {
                            e.preventDefault();
                            const items = Array.from(
                              document.querySelectorAll("[data-item]"),
                            );
                            items[
                              items.indexOf(e.currentTarget) +
                                (e.key === "ArrowDown" ? 1 : -1)
                            ]
                              ?.querySelector("input")
                              ?.focus();
                          }
                        }}
                      >
                        <div className="bar mb-4">
                          <b>Item {i + 1}</b>
                          <span
                            className={
                              p && l.quantity && l.unit && !mismatch
                                ? "text-emerald-700"
                                : "text-amber-700"
                            }
                          >
                            {l.status ||
                              (p ? "Manual Match" : "Product Not Found")}
                          </span>
                          {!frozen && lines.length > 1 && (
                            <button
                              aria-label="Remove row"
                              onClick={() =>
                                update(lines.filter((_, j) => i !== j))
                              }
                            >
                              <Trash2 />
                            </button>
                          )}
                        </div>
                        {l.original && <p className="mb-3">{l.original}</p>}
                        {l.alternatives?.map((a, j) => (
                          <div key={a.id} className="mb-2 text-sm">
                            <b>
                              {j ? "Alternative" : "Candidate"} · {a.name} ·{" "}
                              {a.sku}
                            </b>{" "}
                            · {a.method}
                            {["fuzzy", "specification"].includes(a.method)
                              ? " · Close text match"
                              : ""}
                            {a.matched.length > 0 && (
                              <p>Matched · {a.matched.join(", ")}</p>
                            )}
                            {a.missing.length > 0 && (
                              <p>Missing · {a.missing.join(", ")}</p>
                            )}
                            {a.conflicts.length > 0 ? (
                              <p className="text-red-700">
                                Conflicts · {a.conflicts.join(", ")}. Check
                                original specifications.
                              </p>
                            ) : (
                              !frozen &&
                              a.id !== p?.id && (
                                <button
                                  className="link"
                                  onClick={() =>
                                    patch(i, {
                                      product_id: a.id,
                                      reason: "Manual",
                                      status: "Manual Match",
                                    })
                                  }
                                >
                                  Select {a.sku}
                                </button>
                              )
                            )}
                          </div>
                        ))}
                        <fieldset className="grid gap-3" disabled={frozen}>
                          <label>
                            Product description
                            <input
                              value={l.source}
                              onChange={(e) =>
                                patch(i, {
                                  source: e.target.value,
                                  product_id: null,
                                  suggestion: undefined,
                                  reason: "Unmatched",
                                  status: "Product Not Found",
                                  alternatives: [],
                                })
                              }
                            />
                          </label>
                          <label>
                            Catalogue product
                            {frozen ? (
                              <input value={p?.name || "—"} readOnly />
                            ) : (
                              <select
                                className="w-full"
                                value={p?.id || ""}
                                onChange={(e) =>
                                  patch(i, {
                                    product_id: +e.target.value || null,
                                    reason: "Manual",
                                    status: "Manual Match",
                                  })
                                }
                              >
                                <option value="">Select a product</option>
                                {selection.map((p) => (
                                  <option key={p.id} value={p.id}>
                                    {p.name} · {p.sku}
                                  </option>
                                ))}
                              </select>
                            )}
                          </label>
                          {!frozen && (
                            <div className="bar">
                              <button
                                className="link"
                                onClick={() =>
                                  run(async () => {
                                    const r = await request("/match", {
                                      source: l.source,
                                      customer: order.customer || null,
                                    });
                                    patch(i, r);
                                  })
                                }
                              >
                                Rematch
                              </button>
                              {owner && p && order.customer && (
                                <button
                                  className="link"
                                  onClick={() => {
                                    if (
                                      confirm(
                                        "Approve “" +
                                          l.source +
                                          "” as a customer alias for " +
                                          order.customer +
                                          " → " +
                                          p.sku +
                                          "?",
                                      )
                                    )
                                      run(async () => {
                                        await request(
                                          "/products/" + p.id + "/customer-aliases",
                                          {
                                            customer: order.customer,
                                            alias: l.source,
                                            confirmed: true,
                                          },
                                        );
                                        patch(i, { status: "Customer Alias" });
                                      });
                                  }}
                                >
                                  Approve customer alias
                                </button>
                              )}
                              {owner && p && (
                                <button
                                  className="link"
                                  onClick={() => {
                                    if (
                                      confirm(
                                        "Approve “" +
                                          l.source +
                                          "” as an alias for " +
                                          p.sku +
                                          " in this business?",
                                      )
                                    )
                                      run(async () => {
                                        const saved = await request(
                                          "/products/" + p.id + "/aliases",
                                          {
                                            alias: l.source,
                                            version: p.version,
                                            confirmed: true,
                                          },
                                        );
                                        link((old) => [
                                          ...old.filter(
                                            (v) => v.id !== saved.id,
                                          ),
                                          saved,
                                        ]);
                                        patch(i, { status: "Approved Alias" });
                                      });
                                  }}
                                >
                                  Approve alias
                                </button>
                              )}
                              {owner && !p && (
                                <button
                                  className="link"
                                  onClick={() => {
                                    const sku = prompt(
                                      "Enter a new SKU for " + l.source,
                                    );
                                    if (sku)
                                      run(async () => {
                                        const key = await request("/products", {
                                          sku,
                                          name: l.source,
                                          unit: l.unit,
                                        });
                                        patch(i, {
                                          product_id: key,
                                          status: "Manual Match",
                                          reason: "Manual",
                                        });
                                      });
                                  }}
                                >
                                  Add missing product
                                </button>
                              )}
                            </div>
                          )}
                          {!frozen && !p && data.provider !== "off" && (
                            <Suggest
                              key={order.id + "-" + i + "-" + l.source}
                              source={l.source}
                            />
                          )}
                          {!p && suggestion && (
                            <p>
                              Possible match · {suggestion.name} — verify
                              specifications
                            </p>
                          )}
                          {p && (
                            <p>
                              {p.sku} · {p.brand || "Brand unknown"} ·{" "}
                              {p.price === null
                                ? "Price unavailable"
                                : "₹" + p.price}{" "}
                              · Catalogue unit {p.unit || "unknown"} · Amount{" "}
                              {amounts[i] === null
                                ? "Unavailable"
                                : currency(amounts[i]!)}
                            </p>
                          )}
                          <div className="grid grid-cols-2 gap-4">
                            <label>
                              Quantity
                              <input
                                type="number"
                                min="0"
                                step="any"
                                placeholder="Missing"
                                value={l.quantity ?? ""}
                                onChange={(e) =>
                                  patch(i, {
                                    quantity: e.target.value
                                      ? +e.target.value
                                      : null,
                                  })
                                }
                              />
                            </label>
                            <label>
                              Unit
                              <input
                                placeholder="Missing"
                                value={l.unit || ""}
                                onChange={(e) =>
                                  patch(i, { unit: e.target.value || null })
                                }
                              />
                            </label>
                          </div>
                        </fieldset>
                        {mismatch && (
                          <p className="mt-3 text-amber-700">
                            Unit differs from catalogue. Verify packaging and
                            quantity. No conversion applied.
                          </p>
                        )}
                      </section>
                    );
                  })}
                  {!frozen && (
                    <>
                      <button
                        className="link"
                        onClick={() =>
                          update([
                            ...lines,
                            {
                              source: "",
                              product_id: null,
                              unit: null,
                              quantity: null,
                              reason: "Unmatched",
                              status: "Product Not Found",
                              alternatives: [],
                              revision: 0,
                            },
                          ])
                        }
                      >
                        <Plus />
                        Add item
                      </button>
                      <div className="sticky-bar flex gap-3 flex-wrap items-center justify-between">
                        <div className="flex gap-2 flex-wrap">
                          <Button
                            disabled={!owner}
                            variant="destructive"
                            onClick={() =>
                              confirm("Reject this order permanently?") &&
                              submit("Rejected")
                            }
                          >
                            Reject
                          </Button>
                          <Button
                            variant="outline"
                            onClick={() => update(order.lines.map((l) => ({ ...l })))}
                          >
                            Undo unsaved
                          </Button>
                          <Button
                            variant="outline"
                            onClick={() => submit("Pending")}
                          >
                            Save changes
                          </Button>
                        </div>
                        <Button
                          disabled={
                            !owner ||
                            lines.some(
                              (l) =>
                                unmatched(l) ||
                                !l.unit?.trim() ||
                                !l.quantity ||
                                l.quantity <= 0 ||
                                !l.source.trim(),
                            )
                          }
                          onClick={() =>
                            confirm(
                              "Confirm all products, specifications, quantities and units? Approval locks this order.",
                            ) && submit("Approved")
                          }
                        >
                          <ShieldCheck />
                          {(() => {
                            const missingQtyCnt = lines.filter((l) => l.quantity == null || l.quantity <= 0).length;
                            const unmatchedCnt = lines.filter(unmatched).length;
                            if (missingQtyCnt > 0) return `Confirm ${missingQtyCnt} quantit${missingQtyCnt === 1 ? "y" : "ies"} to approve`;
                            if (unmatchedCnt > 0) return `Match ${unmatchedCnt} product${unmatchedCnt === 1 ? "" : "s"} to continue`;
                            if (lines.some(l => !l.unit?.trim())) return "Confirm missing units";
                            if (lines.some(l => !l.source.trim())) return "Enter missing source text";
                            return "Approve order";
                          })()}
                        </Button>
                      </div>
                      <ClarificationPanel orderId={order.id} request={request} />
                    </>
                  )}
                  {!viewer && order.status === "Approved" && (
                    <div className="bar">
                      <Button
                        onClick={() =>
                          run(
                            async () => {
                              const blob = await request(
                                "/orders/" + order.id + "/excel",
                                {},
                              );
                              const a = document.createElement("a");
                              a.href = URL.createObjectURL(blob);
                              a.download =
                                (demo ? "DEMO-" : "") + ref(order.id) + ".xlsx";
                              a.click();
                              setTimeout(
                                () => URL.revokeObjectURL(a.href),
                                30000,
                              );
                            },
                            () => showOrder(order.id),
                          )
                        }
                      >
                        <Download />
                        Export Excel
                      </Button>
                      <Button
                        variant="outline"
                        onClick={() =>
                          run(
                            async () => {
                              const blob = await request(
                                "/orders/" + order.id + "/tally-excel",
                                {},
                              );
                              const a = document.createElement("a");
                              a.href = URL.createObjectURL(blob);
                              a.download =
                                (demo ? "DEMO-" : "") + "TALLY-" + ref(order.id) + ".xlsx";
                              a.click();
                              setTimeout(
                                () => URL.revokeObjectURL(a.href),
                                30000,
                              );
                            },
                            () => showOrder(order.id),
                          )
                        }
                      >
                        <Download />
                        TallyPrime Excel
                      </Button>
                      <Button
                        variant="outline"
                        onClick={() =>
                          run(
                            async () => {
                              const blob = await request(
                                "/orders/" + order.id + "/tally-xml",
                                {},
                              );
                              const a = document.createElement("a");
                              a.href = URL.createObjectURL(blob);
                              a.download =
                                (demo ? "DEMO-" : "") + "TALLY-" + ref(order.id) + ".xml";
                              a.click();
                              setTimeout(
                                () => URL.revokeObjectURL(a.href),
                                30000,
                              );
                            },
                            () => showOrder(order.id),
                          )
                        }
                      >
                        <Download />
                        Tally XML
                      </Button>
                      <Button
                        variant="outline"
                        onClick={() =>
                          run(
                            async () => {
                              const blob = await request(
                                "/orders/" + order.id + "/confirmation-pdf",
                                {},
                              );
                              const a = document.createElement("a");
                              a.href = URL.createObjectURL(blob);
                              a.download =
                                (demo ? "DEMO-" : "") + "Confirmation-" + ref(order.id) + ".pdf";
                              a.click();
                              setTimeout(
                                () => URL.revokeObjectURL(a.href),
                                30000,
                              );
                            },
                            () => showOrder(order.id),
                          )
                        }
                      >
                        <FileText />
                        Confirmation PDF
                      </Button>
                      <Button
                        variant="outline"
                        onClick={() =>
                          run(
                            async () => {
                              const res = await request("/orders/" + order.id + "/repeat", {});
                              return res.id;
                            },
                            (id) => showOrder(id),
                          )
                        }
                      >
                        <Repeat />
                        Repeat order
                      </Button>
                      <Button
                        variant="outline"
                        onClick={() => {
                          const followUp = prompt(
                            "Optional follow-up order text (leave blank to copy lines as a revision draft):",
                          );
                          if (followUp !== null)
                            run(
                              async () => {
                                const res = await request("/orders/" + order.id + "/revise", {
                                  raw: followUp || null,
                                });
                                return res.id;
                              },
                              (id) => showOrder(id),
                            );
                        }}
                      >
                        <GitBranch />
                        Revise
                      </Button>
                    </div>
                  )}
                </div>
              </div>
            </>
          )}
          {page === 6 && (
            <CustomersView request={request} onOpenOrder={showOrder} />
          )}
          {page === 7 && (
            <div className="grid gap-5">
              {catHealth && (
                <section className="grid gap-3">
                  <div className="bar">
                    <h2>Catalogue Health</h2>
                    <button className="link" onClick={() => go(2)}>
                      Open Catalogue <ArrowRight />
                    </button>
                  </div>
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-sm">
                    <div className="border border-slate-200 rounded-lg p-3">
                      <div className="text-slate-500">Total products</div>
                      <strong className="text-xl">{catHealth.total_products}</strong>
                    </div>
                    <div className="border border-slate-200 rounded-lg p-3">
                      <div className="text-slate-500">Missing prices</div>
                      <strong className="text-xl text-amber-600">{catHealth.missing_prices}</strong>
                    </div>
                    <div className="border border-slate-200 rounded-lg p-3">
                      <div className="text-slate-500">Missing units</div>
                      <strong className="text-xl text-amber-600">{catHealth.missing_units}</strong>
                    </div>
                    <div className="border border-slate-200 rounded-lg p-3">
                      <div className="text-slate-500">Missing brands</div>
                      <strong className="text-xl">{catHealth.missing_brands}</strong>
                    </div>
                  </div>
                </section>
              )}
              {analytics && (
                <div className="grid md:grid-cols-3 gap-5">
                  <section className="grid gap-2">
                    <b>Top ordered products</b>
                    {analytics.top_products.map((tp) => (
                      <div key={tp.name} className="flex justify-between text-sm border-b border-slate-100 py-1.5">
                        <span className="truncate">{tp.name}</span>
                        <b>{tp.count}</b>
                      </div>
                    ))}
                    {analytics.top_products.length === 0 && <p className="text-sm text-slate-500">No product history yet.</p>}
                  </section>
                  <section className="grid gap-2">
                    <b>Top customers</b>
                    {analytics.top_customers.map((tc) => (
                      <div key={tc.name} className="flex justify-between text-sm border-b border-slate-100 py-1.5">
                        <span className="truncate">{tc.name}</span>
                        <b>{tc.count}</b>
                      </div>
                    ))}
                    {analytics.top_customers.length === 0 && <p className="text-sm text-slate-500">No customer history yet.</p>}
                  </section>
                  <section className="grid gap-2">
                    <b>Orders by source</b>
                    {Object.entries(analytics.by_source).map(([src, cnt]) => (
                      <div key={src} className="flex justify-between text-sm border-b border-slate-100 py-1.5">
                        <span className="capitalize">{src}</span>
                        <b>{cnt}</b>
                      </div>
                    ))}
                  </section>
                </div>
              )}
            </div>
          )}
          {page === 8 && (
            <OnboardingChecklist
              totalProducts={catHealth?.total_products ?? 0}
              totalOrders={data.total}
              approvedOrders={data.counts.Approved ?? 0}
              customerCount={customerList.length}
              profileConfigured={Boolean(bizProfile?.legal_name)}
              healthyCatalogue={
                (catHealth?.missing_prices ?? 1) === 0 &&
                (catHealth?.missing_units ?? 1) === 0
              }
              exportsTotal={analytics?.exports_total ?? 0}
              onNavigate={go}
            />
          )}
          {page === 9 && (
            <QuotationsView
              api={api}
              headers={session}
              owner={owner}
              request={request}
              onOpenOrder={showOrder}
            />
          )}
          {page === 10 && (
            <BookletsView key={pilotBrand} initialBrand={pilotBrand}
              api={api}
              headers={session}
              owner={owner}
              request={request}
            />
          )}
          {page === 4 && (
            <div className="grid gap-5">
              <BusinessProfileView owner={owner} request={request} />
              <section className="grid gap-4">
              <h2>Workspace configuration</h2>
              <p>
                Business · {data.business} · {data.role}
              </p>
              <p>
                Extraction · Local rules. Optional AI suggestions ·{" "}
                {data.provider}
              </p>
              <p>
                Matching · SKU, barcode, customer alias, business alias, name, then specification-safe suggestions.
              </p>
              <p>
                Excel &amp; Tally · Export Excel, TallyPrime Excel, Tally XML, and Order Confirmation PDF are available on approved orders. Tally desktop import remains unverified.
              </p>
              <div className="border-t border-slate-200 pt-4 flex items-center justify-between">
                <div>
                  <b>Table density</b>
                  <p className="text-xs text-slate-500">Choose compact or comfortable row spacing</p>
                </div>
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => setCompactDensity(!compactDensity)}
                >
                  {compactDensity ? "Compact" : "Comfortable"}
                </Button>
              </div>
            </section>
            </div>
          )}
        </fieldset>
      </main>
    </div>
  );
}
