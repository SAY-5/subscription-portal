import { ReactNode } from "react";

interface Props {
  title: string;
  body?: string;
  action?: ReactNode;
}

export function EmptyState({ title, body, action }: Props) {
  return (
    <div className="rounded-xl border border-dashed border-ink-300/60 bg-white p-8 text-center">
      <p className="text-base font-medium">{title}</p>
      {body ? <p className="mt-1 text-sm text-ink-500">{body}</p> : null}
      {action ? <div className="mt-4">{action}</div> : null}
    </div>
  );
}
