import "@fontsource-variable/inter/index.css";
import "./style.css";
export const metadata = { title: "OrderPilot AI | Order management" };
export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
