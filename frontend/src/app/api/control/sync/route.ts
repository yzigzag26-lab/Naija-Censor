import { NextResponse } from "next/server";

export const dynamic = "force-dynamic";
export const maxDuration = 60;

const BACKEND = process.env.BACKEND_URL || "http://127.0.0.1:8000";

/**
 * Server-side proxy for the protected sync endpoint. The admin token lives only
 * in the server environment — it is never shipped to the browser.
 */
export async function POST() {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 55_000);
  try {
    const response = await fetch(`${BACKEND}/api/v1/internal/sync`, {
      method: "POST",
      headers: {
        accept: "application/json",
        "X-Admin-Token": process.env.ADMIN_TOKEN ?? "dev-admin-token",
      },
      cache: "no-store",
      signal: controller.signal,
    });
    const payload = await response.json().catch(() => ({ detail: "non-JSON response from engine" }));
    return NextResponse.json(payload, { status: response.status });
  } catch (error) {
    return NextResponse.json(
      {
        detail:
          error instanceof Error && error.name === "AbortError"
            ? "Sync timed out — sources may be slow or unreachable."
            : "Engine unreachable. Start the FastAPI backend first.",
      },
      { status: 502 },
    );
  } finally {
    clearTimeout(timer);
  }
}
