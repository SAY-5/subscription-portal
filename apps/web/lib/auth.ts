// Server-side helper to read the JWT from the httpOnly cookie.
// In E2E mock mode this returns a placeholder so server components can
// pretend the user is logged in.
import { cookies } from "next/headers";

const COOKIE_NAME = "sp_access";

export function getAccessTokenFromRequest(): string | undefined {
  if (process.env.WEB_E2E_MOCK === "1") {
    return "mock-token";
  }
  const store = cookies();
  return store.get(COOKIE_NAME)?.value;
}

export const ACCESS_COOKIE = COOKIE_NAME;
