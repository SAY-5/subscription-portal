import Link from "next/link";

const items = [
  { href: "/account/plan", label: "Plan" },
  { href: "/account/delivery", label: "Delivery" },
  { href: "/account/orders", label: "Orders" },
  { href: "/account/payment", label: "Payment" },
];

export function NavBar() {
  return (
    <header className="border-b border-ink-300/30 bg-white">
      <div className="mx-auto flex w-full max-w-4xl flex-wrap items-center justify-between gap-2 px-4 py-3 md:px-6">
        <Link href="/" className="text-base font-semibold tracking-tight">
          Subscription Portal
        </Link>
        <nav aria-label="Primary" className="flex flex-wrap gap-1">
          {items.map((it) => (
            <Link
              key={it.href}
              href={it.href}
              className="min-touch rounded-md px-3 py-2 text-sm text-ink-700 hover:bg-canvas-100 hover:text-accent-600"
            >
              {it.label}
            </Link>
          ))}
        </nav>
      </div>
    </header>
  );
}
