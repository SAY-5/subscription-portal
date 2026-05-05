// Test-only endpoint: resets the mock state. Only callable when
// WEB_E2E_MOCK=1, otherwise returns 404.
import { NextResponse } from "next/server";
import { isMockEnabled, resetMockState } from "@/lib/mock-api";

export const dynamic = "force-dynamic";

export async function POST() {
  if (!isMockEnabled()) {
    return new NextResponse(null, { status: 404 });
  }
  resetMockState();
  return NextResponse.json({ ok: true });
}
