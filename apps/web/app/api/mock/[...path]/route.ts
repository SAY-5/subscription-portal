// Internal proxy route. When WEB_E2E_MOCK=1 the api client routes all
// requests here so client + server render share a single mock-state instance.
import { NextRequest, NextResponse } from "next/server";
import { mockApiCall } from "@/lib/mock-api";

export const dynamic = "force-dynamic";

async function handle(req: NextRequest, ctx: { params: { path: string[] } }) {
  const path = "/api/me/" + (ctx.params.path?.join("/") ?? "");
  const url = new URL(req.url);
  const target = path + (url.search || "");
  let json: unknown;
  if (req.method !== "GET" && req.method !== "DELETE") {
    try {
      json = await req.json();
    } catch {
      json = undefined;
    }
  }
  try {
    const data = await mockApiCall<unknown>(target, { method: req.method, json });
    if (data === undefined) {
      return new NextResponse(null, { status: 204 });
    }
    return NextResponse.json(data);
  } catch (err) {
    const e = err as { status?: number; body?: unknown };
    return NextResponse.json(e.body ?? { code: "internal_error" }, {
      status: e.status ?? 500,
    });
  }
}

export const GET = handle;
export const POST = handle;
export const PATCH = handle;
export const DELETE = handle;
