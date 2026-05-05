interface Props {
  status: string;
}

const palette: Record<string, string> = {
  active: "bg-emerald-50 text-emerald-700",
  scheduled: "bg-blue-50 text-blue-700",
  past_due: "bg-amber-50 text-amber-700",
  paused: "bg-slate-100 text-slate-700",
  cancelled: "bg-red-50 text-red-700",
  shipped: "bg-emerald-50 text-emerald-700",
  skipped: "bg-slate-100 text-slate-600",
};

export function StatusPill({ status }: Props) {
  const cls = palette[status] ?? "bg-slate-100 text-slate-700";
  return (
    <span
      className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ${cls}`}
    >
      {status.replace("_", " ")}
    </span>
  );
}
