"use client";
import { useState } from "react";
import Link from "next/link";
import { Menu, X } from "lucide-react";
import { OrderPilotLogo } from "./brand";
import { PublicPilotWidget } from "./public-pilot";

export function PublicNav() {
  const [open, setOpen] = useState(false);
  return (
    <header className="sticky top-0 z-30 bg-white/95 backdrop-blur border-b border-slate-200">
      <div className="max-w-6xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between">
        <Link href="/" className="flex items-center">
          <OrderPilotLogo />
        </Link>
        <nav className="hidden md:flex items-center gap-7 text-sm font-medium text-slate-600">
          <Link href="/#product" className="hover:text-slate-900">Product</Link>
          <Link href="/#solutions" className="hover:text-slate-900">Solutions</Link>
          <Link href="/demo" className="hover:text-slate-900">Interactive Demo</Link>
          <Link href="/pricing" className="hover:text-slate-900">Pricing</Link>
        </nav>
        <div className="hidden md:flex items-center gap-3 text-sm font-medium">
          <Link href="/login" className="px-3.5 py-2 text-slate-700 hover:text-slate-900">Sign in</Link>
          <Link href="/app" className="px-4 py-2 rounded-lg bg-blue-600 text-white hover:bg-blue-700 transition-colors">
            Open Workspace
          </Link>
        </div>
        <button
          type="button"
          className="md:hidden p-2 text-slate-700"
          aria-label="Toggle navigation"
          onClick={() => setOpen(!open)}
        >
          {open ? <X size={20} /> : <Menu size={20} />}
        </button>
      </div>
      {open && (
        <div className="md:hidden border-t border-slate-200 bg-white px-4 py-4 grid gap-3 text-sm font-medium">
          <Link href="/#product" onClick={() => setOpen(false)}>Product</Link>
          <Link href="/#solutions" onClick={() => setOpen(false)}>Solutions</Link>
          <Link href="/demo" onClick={() => setOpen(false)}>Interactive Demo</Link>
          <Link href="/pricing" onClick={() => setOpen(false)}>Pricing</Link>
          <Link href="/login" onClick={() => setOpen(false)}>Sign in</Link>
          <Link href="/app" className="px-4 py-2 rounded-lg bg-blue-600 text-white text-center" onClick={() => setOpen(false)}>
            Open Workspace
          </Link>
        </div>
      )}
    </header>
  );
}

export function PublicFooter() {
  return (
    <>
      <PublicPilotWidget />
      <footer className="border-t border-slate-200 bg-slate-50 py-12 px-4 sm:px-6 text-sm text-slate-600">
      <div className="max-w-6xl mx-auto grid md:grid-cols-4 gap-8">
        <div className="grid gap-2">
          <div className="font-bold text-slate-900">OrderPilot AI</div>
          <p className="text-xs leading-relaxed">
            Intelligent sales order desk for Indian electrical wholesalers and distributors.
          </p>
        </div>
        <div className="grid gap-2">
          <b className="text-slate-900 text-xs uppercase tracking-wider">Product</b>
          <Link href="/#product" className="hover:text-slate-900">Order Extraction</Link>
          <Link href="/#quotations" className="hover:text-slate-900">Smart Quotations</Link>
          <Link href="/#booklets" className="hover:text-slate-900">Product Booklets</Link>
          <Link href="/demo" className="hover:text-slate-900">Interactive Demo</Link>
        </div>
        <div className="grid gap-2">
          <b className="text-slate-900 text-xs uppercase tracking-wider">Workspace</b>
          <Link href="/login" className="hover:text-slate-900">Sign in</Link>
          <Link href="/signup" className="hover:text-slate-900">Create account</Link>
          <Link href="/onboarding" className="hover:text-slate-900">Onboarding</Link>
          <Link href="/pricing" className="hover:text-slate-900">Pricing</Link>
        </div>
        <div className="grid gap-2">
          <b className="text-slate-900 text-xs uppercase tracking-wider">Trust &amp; Legal</b>
          <Link href="/privacy" className="hover:text-slate-900">Privacy Policy</Link>
          <Link href="/terms" className="hover:text-slate-900">Terms of Service</Link>
        </div>
      </div>
      <div className="max-w-6xl mx-auto mt-10 pt-6 border-t border-slate-200 text-xs text-slate-500 flex flex-wrap justify-between gap-2">
        <span>© 2026 OrderPilot AI. Built for wholesale operations.</span>
        <span>Human approval required on every order.</span>
      </div>
    </footer>
    </>
  );
}
