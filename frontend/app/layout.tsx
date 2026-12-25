import "@fontsource-variable/inter/index.css";
import "./style.css";

export const metadata = {
  title: "OrderPilot — Every Order Matters.",
  description:
    "AI-powered order management for Indian wholesalers and distributors. Turn WhatsApp messages, photos, PDFs, and Excel sheets into verified orders, quotations, and catalogues.",
  icons: {
    icon: [
      { url: "/favicon.svg", type: "image/svg+xml" },
      { url: "/favicon.ico", sizes: "32x32" },
    ],
    apple: "/apple-touch-icon.png",
  },
};

export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
