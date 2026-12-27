import { API_BASE } from "@/lib/api";

export default function ApiErrorBanner({ error }: { error: string }) {
  return (
    <div className="rounded-lg border border-amber-300 bg-amber-50 p-4 text-sm text-amber-900">
      <p className="font-semibold">Can&apos;t reach the backend API.</p>
      <p className="mt-1">
        Tried: <code className="rounded bg-amber-100 px-1 py-0.5">{API_BASE}</code>
      </p>
      <p className="mt-1 text-amber-700">
        If you&apos;re running this locally, make sure the FastAPI backend is running (
        <code className="rounded bg-amber-100 px-1 py-0.5">uvicorn main:app</code> from{" "}
        <code className="rounded bg-amber-100 px-1 py-0.5">app/backend/</code>). If this is the
        deployed site, the backend may not be deployed yet, or{" "}
        <code className="rounded bg-amber-100 px-1 py-0.5">NEXT_PUBLIC_API_BASE</code> may need to
        be set to its URL.
      </p>
      <p className="mt-2 text-xs text-amber-600">Details: {error}</p>
    </div>
  );
}
