interface Props {
  title?: string;
  message?: string;
}

export function ErrorState({ title = "Something went wrong", message }: Props) {
  return (
    <div
      role="alert"
      className="rounded-xl border border-red-200 bg-red-50 p-6 text-red-800"
      data-testid="error-state"
    >
      <p className="font-medium">{title}</p>
      {message ? <p className="mt-1 text-sm">{message}</p> : null}
    </div>
  );
}
