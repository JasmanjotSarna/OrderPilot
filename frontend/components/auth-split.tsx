"use client";
import Link from "next/link";
import { Check, ShieldCheck } from "lucide-react";
import { OrderPilotLogo, OrderPilotMark } from "./brand";

export function AuthSplitLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="min-h-screen grid lg:grid-cols-12 bg-slate-50">
      {/* Left Desktop Brand Composition */}
      <div className="hidden lg:flex lg:col-span-5 bg-slate-950 text-white p-10 flex-col justify-between border-r border-slate-800">
        <div>
          <Link href="/" className="inline-flex items-center">
            <OrderPilotLogo dark />
          </Link>
          <div className="mt-12 grid gap-4">
            <div className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-blue-300">
              <OrderPilotMark size={20} variant="brand" animated />
              From chaos to clarity
            </div>
            <h2 className="text-2xl font-bold tracking-tight leading-snug">
              Every customer order, verified before dispatch.
            </h2>
            <p className="text-sm text-slate-400 leading-relaxed">
              Convert WhatsApp Hinglish messages, scanned POs, and Excel sheets into structured sales orders, quotations, and Tally exports.
            </p>
          </div>
        </div>

        {/* Live transformation preview card */}
        <div className="rounded-2xl bg-slate-900 border border-slate-800 p-5 grid gap-3.5 text-xs">
          <div className="flex items-center justify-between text-slate-400">
            <span>WHATSAPP ENQUIRY</span>
            <span className="text-emerald-400 inline-flex items-center gap-1">
              <ShieldCheck size={13} /> Human verified
            </span>
          </div>
          <div className="rounded-lg bg-slate-950/70 border border-slate-800 p-3 text-slate-300 leading-relaxed">
            &ldquo;Havells 1.5 red wire 10 coil, 32A DP MCB 15 pcs, rate purana lagana.&rdquo;
          </div>
          <div className="grid gap-2">
            <div className="flex items-center justify-between bg-slate-950/50 border border-slate-800 rounded-lg px-3 py-2">
              <div>
                <div className="font-medium text-white">Havells 1.5 sqmm Red Wire 90m</div>
                <div className="text-slate-400 tabular-nums">10 coil</div>
              </div>
              <span className="inline-flex items-center gap-1 text-emerald-400 font-medium">
                <Check size={12} /> Matched
              </span>
            </div>
            <div className="flex items-center justify-between bg-slate-950/50 border border-slate-800 rounded-lg px-3 py-2">
              <div>
                <div className="font-medium text-white">32A Double Pole MCB</div>
                <div className="text-slate-400 tabular-nums">15 pcs</div>
              </div>
              <span className="text-amber-300 font-medium">Confirm brand</span>
            </div>
          </div>
        </div>

        <div className="text-xs text-slate-500">
          Isolated multi-tenant workspace · No invented quantities
        </div>
      </div>

      {/* Right Form Column */}
      <div className="lg:col-span-7 flex flex-col justify-center items-center px-4 py-10 sm:px-8">
        <div className="w-full max-w-md bg-white border border-slate-200 rounded-2xl p-6 sm:p-8 shadow-sm grid gap-5">
          <div className="lg:hidden">
            <Link href="/" className="inline-flex items-center">
              <OrderPilotLogo />
            </Link>
          </div>
          {children}
        </div>
      </div>
    </div>
  );
}
