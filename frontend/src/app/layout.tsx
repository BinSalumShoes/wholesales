import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "WholesalePro ERP",
  description: "Wholesale & Inventory Management System for Tanzania & Zanzibar",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className="antialiased">{children}</body>
    </html>
  );
}
