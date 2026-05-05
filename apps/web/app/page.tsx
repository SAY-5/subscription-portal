import Link from "next/link";

const cards = [
  {
    href: "/account/plan",
    title: "Your plan",
    body: "View your active plan, price, and renewal date.",
  },
  {
    href: "/account/delivery",
    title: "Delivery preferences",
    body: "Frequency, preferred day of week, shipping address.",
  },
  {
    href: "/account/orders",
    title: "Upcoming orders",
    body: "Skip or reschedule any scheduled order.",
  },
  {
    href: "/account/payment",
    title: "Payment methods",
    body: "Add, remove, or change your default card.",
  },
];

export default function Home() {
  return (
    <section>
      <h1 className="text-3xl font-semibold tracking-tight sm:text-4xl">Subscription portal</h1>
      <p className="mt-2 max-w-2xl text-ink-500">
        Manage your subscription end-to-end — your plan, delivery preferences, upcoming orders, and
        payment methods. Every action is reversible from this dashboard.
      </p>
      <div className="mt-6 grid gap-4 sm:grid-cols-2">
        {cards.map((c) => (
          <Link
            key={c.href}
            href={c.href}
            className="block rounded-xl border border-ink-300/40 bg-white p-5 shadow-sm transition hover:border-accent-500 hover:shadow-md"
          >
            <h2 className="text-lg font-semibold">{c.title}</h2>
            <p className="mt-1 text-sm text-ink-500">{c.body}</p>
          </Link>
        ))}
      </div>
    </section>
  );
}
