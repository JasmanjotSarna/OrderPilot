"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { ChevronDown, Menu, X } from "lucide-react";
import { AnimatedLogo } from "./animated-logo";
import { PublicPilotWidget } from "./public-pilot";

const PRODUCT_LINKS = [
  { href: "/product#capture", title: "Order Capture", desc: "WhatsApp text, photos, PDFs, Excel & CSV" },
  { href: "/product#match", title: "Catalogue Matching", desc: "Spec-safe electrical matching & aliases" },
  { href: "/product#review", title: "Split-Screen Review", desc: "Side-by-side verification & approval" },
  { href: "/product#quotations", title: "Smart Quotations", desc: "Decimal GST totals, margins & 4 PDF templates" },
  { href: "/product#booklets", title: "Booklet Studio", desc: "Shareable branded product catalogues" },
];

export function PublicNav() {
  const [open, setOpen] = useState(false);
  const [prodOpen, setProdOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 12);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  return (
    <header
      className={`sticky top-0 z-30 transition-all duration-200 ${
        scrolled
          ? "bg-white/95 backdrop-blur border-b border-slate-200 shadow-xs"
          : "bg-white border-b border-slate-200/70"
      }`}
    >
      <div className="max-w-6xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between">
        <Link href="/" className="flex items-center">
          <AnimatedLogo size={30} />
        </Link>

        <nav className="hidden md:flex items-center gap-7 text-sm font-medium text-slate-600">
          <div
            className="relative"
            onMouseEnter={() => setProdOpen(true)}
            onMouseLeave={() => setProdOpen(false)}
          >
            <button
              type="button"
              onClick={() => setProdOpen((v) => !v)}
              aria-expanded={prodOpen}
              className="inline-flex items-center gap-1 hover:text-slate-950 py-2"
            >
              Product <ChevronDown size={14} className={`transition-transform ${prodOpen ? "rotate-180" : ""}`} />
            </button>
            {prodOpen && (
              <div className="absolute left-0 top-full pt-1 w-80 z-40">
                <div className="bg-white border border-slate-200 rounded-xl shadow-lg p-2 grid gap-0.5">
                  {PRODUCT_LINKS.map((item) => (
                    <Link
                      key={item.href}
                      href={item.href}
                      onClick={() => setProdOpen(false)}
                      className="rounded-lg px-3 py-2 hover:bg-slate-50 transition-colors block"
                    >
                      <div className="text-sm font-medium text-slate-900">{item.title}</div>
                      <div className="text-xs text-slate-500">{item.desc}</div>
                    </Link>
                  ))}
                  <div className="border-t border-slate-100 mt-1 pt-1">
                    <Link
                      href="/product"
                      onClick={() => setProdOpen(false)}
                      className="block rounded-lg px-3 py-1.5 text-xs font-semibold text-blue-600 hover:bg-blue-50"
                    >
                      Explore full 7-step product tour →
                    </Link>
                  </div>
                </div>
              </div>
            )}
          </div>
          <Link href="/how-it-works" className="hover:text-slate-950">How it works</Link>
          <Link href="/pricing" className="hover:text-slate-950">Pricing</Link>
          <Link href="/help" className="hover:text-slate-950">Help</Link>
        </nav>

        <div className="hidden md:flex items-center gap-3 text-sm font-medium">
          <Link href="/login" className="px-3.5 py-2 text-slate-700 hover:text-slate-950">Log in</Link>
          <Link
            href="/signup"
            className="px-4 py-2 rounded-lg bg-[#315EFB] text-white hover:bg-[#1746D8] transition-colors"
          >
            Get started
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
          <Link href="/product" onClick={() => setOpen(false)}>Product</Link>
          <Link href="/how-it-works" onClick={() => setOpen(false)}>How it works</Link>
          <Link href="/pricing" onClick={() => setOpen(false)}>Pricing</Link>
          <Link href="/help" onClick={() => setOpen(false)}>Help</Link>
          <Link href="/login" onClick={() => setOpen(false)}>Log in</Link>
          <Link
            href="/signup"
            className="px-4 py-2 rounded-lg bg-[#315EFB] text-white text-center"
            onClick={() => setOpen(false)}
          >
            Get started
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
            <div className="font-bold text-slate-950">OrderPilot</div>
            <p className="text-xs leading-relaxed">
              AI-powered order management for Indian electrical wholesalers and distributors. Every Order Matters.
            </p>
          </div>
          <div className="grid gap-2">
            <b className="text-slate-900 text-xs uppercase tracking-wider">Product</b>
            <Link href="/product" className="hover:text-slate-900">Product Tour</Link>
            <Link href="/solutions" className="hover:text-slate-900">Solutions</Link>
            <Link href="/demo" className="hover:text-slate-900">Interactive Demo</Link>
            <Link href="/app" className="hover:text-slate-900">Local Demo Workspace</Link>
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
          <span>© 2026 OrderPilot. Built for Indian wholesale operations.</span>
          <span>Human approval required on every order.</span>
        </div>
      </footer>
    </>
  );
}
