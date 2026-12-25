import { useEffect, useState } from "react";
import { Button } from "./ui/button";
type Row = {
  row: number;
  action: string;
  sku: string;
  name: string;
  note: string;
  version: number | null;
  changes: Record<string, unknown>;
  values: Record<string, unknown>;
};
type Totals = {
  add: number;
  update: number;
  skip: number;
  review: number;
  error: number;
};
type Preview = {
  headers: string[];
  sheets: string[];
  fields: Record<string, string>;
  mapping: Record<string, number>;
  rows: Row[];
  summary?: Totals;
  digest?: string;
};
type Log = Totals & { id: string; created: string };
function totals(s: Totals) {
  return `Add ${s.add} · Update ${s.update} · Skip ${s.skip} · Review ${s.review} · Errors ${s.error}`;
}
export default function Importer({
  api,
  headers,
  refresh,
}: {
  api: string;
  headers: Record<string, string>;
  refresh: () => void;
}) {
  const [content, file] = useState(""),
    [sheet, choose] = useState(""),
    [mode, select] = useState("add"),
    [preview, show] = useState<Preview>(),
    [mapping, map] = useState<Record<string, number>>({}),
    [resolve, decide] = useState<Record<string, string>>({}),
    [busy, wait] = useState(""),
    [error, fail] = useState(""),
    [logs, list] = useState<Log[]>([]),
    [saved, save] = useState<Log>(),
    [offset, skip] = useState(0),
    [issues, filter] = useState(false),
    [dirty, change] = useState(false);
  useEffect(() => {
    fetch(api + "/imports", { headers })
      .then((r) => {
        if (!r.ok) throw Error("Cannot load import history");
        return r.json();
      })
      .then(list)
      .catch((e) => fail(e.message));
  }, [api, headers, saved]);
  async function download(path: string, name: string) {
    try {
      const r = await fetch(api + "/imports/" + path, { headers });
      if (!r.ok) throw Error("Download unavailable");
      const a = document.createElement("a");
      a.href = URL.createObjectURL(await r.blob());
      a.download = name + ".xlsx";
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 5000);
    } catch (e) {
      fail((e as Error).message);
    }
  }
  async function check(
    value = content,
    tab = sheet,
    detect = false,
    commit = false,
  ) {
    wait(commit ? "Importing validated rows…" : "Validating all rows…");
    fail("");
    try {
      const r = await fetch(api + "/imports", {
        method: "POST",
        headers: { ...headers, "Content-Type": "application/json" },
        body: JSON.stringify({
          content: value,
          sheet: tab || null,
          mapping: detect ? undefined : mapping,
          mode,
          resolve: detect ? {} : resolve,
          confirm: commit ? preview?.digest : undefined,
        }),
      });
      const data = await r.json();
      if (!r.ok)
        throw Error(
          typeof data.detail === "string"
            ? data.detail
            : "Check the file and column mapping",
        );
      if (commit) {
        save(data);
        show(undefined);
        file("");
        refresh();
        return;
      }
      show(data);
      map(data.mapping);
      choose(tab || data.sheets[0]);
      skip(0);
      change(false);
      if (detect) decide({});
    } catch (e) {
      fail((e as Error).message);
      change(true);
    } finally {
      wait("");
    }
  }
  const rows = preview?.rows.filter((r) => !issues || r.note) || [];
  return (
    <section>
      <div className="bar">
        <h2>Import catalogue</h2>
        <button
          className="link"
          onClick={() => download("template", "Catalogue")}
        >
          Download template
        </button>
      </div>
      <p>
        CSV or values-only XLSX · Up to 5 MiB and 5,000 rows. Keep codes as
        text. Use | between approved aliases.
      </p>
      <fieldset disabled={!!busy} className="grid gap-4 mt-4 min-w-0">
        <input
          aria-label="Catalogue file"
          type="file"
          accept=".xlsx,.csv"
          onChange={async (e) => {
            const f = e.target.files?.[0];

            if (!f) return;
            save(undefined);
            show(undefined);
            filter(false);
            if (f.size > 5242880) {
              fail("File exceeds 5 MiB");
              return;
            }
            const reader = new FileReader();
            reader.onload = () => {
              const value = String(reader.result).split(",")[1];
              file(value);
              void check(value, "", true);
            };
            reader.onerror = () => fail("Cannot read file");
            reader.readAsDataURL(f);
          }}
        />
        {busy && (
          <div role="status">
            {busy}
            <progress className="block w-full" />
          </div>
        )}
        {error && (
          <p role="alert" className="text-red-700">
            {error}
          </p>
        )}
        {saved && (
          <div role="status" className="text-emerald-800">
            Import recorded · {totals(saved)}{" "}
            <button
              className="link"
              onClick={() => download(saved.id + "/errors", "Corrections")}
            >
              Download corrections
            </button>
          </div>
        )}
        {preview && (
          <>
            <div className="bar">
              <label>
                Worksheet
                <select
                  value={sheet}
                  onChange={(e) => check(content, e.target.value, true)}
                >
                  {preview.sheets.map((x) => (
                    <option key={x}>{x}</option>
                  ))}
                </select>
              </label>
              <label>
                Import behaviour
                <select
                  value={mode}
                  onChange={(e) => {
                    select(e.target.value);
                    change(true);
                    decide({});
                  }}
                >
                  {[
                    "Add new only",
                    "Update existing only",
                    "Add and update",
                    "Skip duplicates",
                    "Review conflicts",
                  ].map((x, i) => (
                    <option
                      key={x}
                      value={["add", "update", "upsert", "skip", "review"][i]}
                    >
                      {x}
                    </option>
                  ))}
                </select>
              </label>
            </div>
            <details open={!preview.digest}>
              <summary>Column mapping · SKU and product name required</summary>
              <p>
                MRP and Company stay unmapped unless explicitly selected. Blank
                values retain existing data.
              </p>
              <div className="grid gap-3 sm:grid-cols-3 lg:grid-cols-4 my-3">
                {Object.entries(preview.fields).map(([k, name]) => (
                  <label key={k}>
                    {name}
                    <select
                      value={mapping[k] ?? ""}
                      onChange={(e) => {
                        const next = { ...mapping };
                        if (e.target.value === "") delete next[k];
                        else next[k] = +e.target.value;
                        map(next);
                        change(true);
                        decide({});
                      }}
                    >
                      <option value="">Ignore</option>
                      {preview.headers.map((h, i) => (
                        <option value={i} key={i}>
                          {i + 1}. {h}
                        </option>
                      ))}
                    </select>
                  </label>
                ))}
              </div>
            </details>
            <div className="bar">
              <Button variant="outline" onClick={() => check()}>
                Validate preview
              </Button>
              {dirty
                ? "Validate your changes before import"
                : preview.summary && totals(preview.summary)}
              <label className="flex gap-2">
                <input
                  style={{ width: "auto" }}
                  type="checkbox"
                  checked={issues}
                  onChange={(e) => {
                    filter(e.target.checked);
                    skip(0);
                  }}
                />
                Issues only
              </label>
            </div>
            <div className="overflow-auto max-h-96">
              <table>
                <thead>
                  <tr>
                    {["Row", "SKU", "Product", "Action", "Review"].map((t) => (
                      <th key={t}>{t}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {rows.slice(offset, offset + 25).map((r) => (
                    <tr key={r.row}>
                      <td>{r.row}</td>
                      <td>{r.sku}</td>
                      <td>
                        {r.name}
                        <details>
                          <summary>Fields</summary>
                          {Object.entries(r.values).map(([k, v]) => (
                            <p key={k}>
                              {k} · {String(v)}
                            </p>
                          ))}
                        </details>
                      </td>
                      <td>{r.action}</td>
                      <td>
                        {r.note}
                        {Object.entries(r.changes).map(([k, v]) => (
                          <p key={k}>
                            {k} · {(v as unknown[]).join(" → ")}
                          </p>
                        ))}
                        {r.action === "review" && (
                          <select
                            aria-label={"Decision row " + r.row}
                            value={resolve[r.row] || ""}
                            onChange={(e) => {
                              decide({ ...resolve, [r.row]: e.target.value });
                              change(true);
                            }}
                          >
                            <option value="" disabled>
                              Choose…
                            </option>
                            <option value="skip">Skip</option>
                            <option value={r.version ? "update" : "add"}>
                              {r.version
                                ? "Replace mapped fields"
                                : "Add this row"}
                            </option>
                          </select>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="bar">
              <button disabled={!offset} onClick={() => skip(offset - 25)}>
                Previous rows
              </button>
              {rows.length} rows · Page {offset / 25 + 1}
              <button
                disabled={offset + 25 >= rows.length}
                onClick={() => skip(offset + 25)}
              >
                Next rows
              </button>
            </div>
            <p>
              Only validated additions and updates will be applied. Confirming
              approves mapped aliases. Errors and skips will be reported.
            </p>
            <Button
              disabled={dirty || !preview.digest || !!preview.summary?.review}
              onClick={() => {
                if (
                  confirm("Apply these catalogue changes and approved aliases?")
                )
                  void check(content, sheet, false, true);
              }}
            >
              Confirm import
            </Button>
          </>
        )}
        <details>
          <summary>Import history</summary>
          {logs.map((x) => (
            <p key={x.id}>
              {new Date(x.created).toLocaleString("en-IN")} · {totals(x)}{" "}
              <button
                className="link"
                onClick={() => download(x.id + "/errors", "Corrections")}
              >
                Corrections
              </button>
            </p>
          ))}
        </details>
      </fieldset>
    </section>
  );
}
