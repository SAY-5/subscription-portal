import "./globals.css";
import type { Metadata } from "next";
import { ReactNode } from "react";
import { NavBar } from "@/components/NavBar";

export const metadata: Metadata = {
  title: "Subscription Portal",
  description: "Manage your subscription, deliveries, orders, and payment methods.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-canvas-50 text-ink-900">
        <NavBar />
        <main className="mx-auto w-full max-w-4xl px-4 py-6 sm:py-8 md:px-6">{children}</main>
      </body>
    </html>
  );
}
