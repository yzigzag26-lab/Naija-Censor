import type {
  CalibrationAudit,
  LiveData,
  Methodology,
  NewsPageData,
  SourceStatus,
  StatesPayload,
  Zone,
} from "./types";

/**
 * Server-side only. The browser never calls the FastAPI origin directly — the
 * Next.js server (or the /api/control proxy) does, which keeps the admin token
 * on the server and avoids mixed-content / localhost issues in preview hosts.
 */
const BACKEND =
  process.env.BACKEND_URL || process.env.INTERNAL_API_URL || "http://127.0.0.1:8000";

const TIMEOUT_MS = 3500;

async function get<T>(path: string): Promise<T | null> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), TIMEOUT_MS);
  try {
    const response = await fetch(`${BACKEND}${path}`, {
      cache: "no-store",
      signal: controller.signal,
      headers: { accept: "application/json" },
    });
    if (!response.ok) throw new Error(`${path} → ${response.status}`);
    return (await response.json()) as T;
  } catch (error) {
    console.error(`[api] ${path} failed:`, error instanceof Error ? error.message : error);
    return null;
  } finally {
    clearTimeout(timer);
  }
}

export const fetchLive = () => get<LiveData>("/api/v1/population/live");
export const fetchStates = () => get<StatesPayload>("/api/v1/population/states");
export const fetchZones = () => get<Zone[]>("/api/v1/population/zones");
export const fetchNews = (pageSize = 12) =>
  get<NewsPageData>(`/api/v1/news/verified?page_size=${pageSize}`);
export const fetchMethodology = () => get<Methodology>("/api/v1/methodology");
export const fetchSources = () => get<SourceStatus[]>("/api/v1/sources/status");
export const fetchCalibrationHistory = () =>
  get<CalibrationAudit[]>("/api/v1/internal/calibration-history?limit=8");

export async function fetchDashboard() {
  const [live, states, zones, news, sources] = await Promise.all([
    fetchLive(),
    fetchStates(),
    fetchZones(),
    fetchNews(),
    fetchSources(),
  ]);
  return { live, states, zones, news, sources };
}

/**
 * Cached variant used by statically generated, revalidated pages (state pages,
 * the state index). `cache: "no-store"` above is right for the live ticker but
 * would force every SEO page to render dynamically; these pages are fine with
 * a 15-minute-old figure because the page states its anchor explicitly.
 */
async function getCached<T>(path: string, seconds: number): Promise<T | null> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), TIMEOUT_MS);
  try {
    const response = await fetch(`${BACKEND}${path}`, {
      next: { revalidate: seconds },
      signal: controller.signal,
      headers: { accept: "application/json" },
    });
    if (!response.ok) throw new Error(`${path} → ${response.status}`);
    return (await response.json()) as T;
  } catch (error) {
    console.error(`[api] ${path} failed:`, error instanceof Error ? error.message : error);
    return null;
  } finally {
    clearTimeout(timer);
  }
}

export const fetchStatesCached = (seconds = 900) =>
  getCached<StatesPayload>("/api/v1/population/states", seconds);
