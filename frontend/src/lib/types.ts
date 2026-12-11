export interface VitalFlows {
  births: number;
  deaths: number;
  net_migration: number;
  net_growth: number;
}

export interface TodayFlows extends VitalFlows {
  seconds_elapsed: number;
}

export interface LiveData {
  server_utc: string;
  anchor_timestamp: string;
  anchor_population: number;
  current_population: number;
  confidence_margin: number;
  confidence_band: { low: number; high: number };
  net_per_second: number;
  births_per_second: number;
  deaths_per_second: number;
  net_migration_per_second: number;
  annual_flows: { births: number; deaths: number; net_migration: number };
  today: TodayFlows;
  year_to_date: VitalFlows;
  day_bounds_utc: { start: string; end: string };
  year_bounds_utc: { start: string; end: string };
  next_milestone: { target: number; remaining: number; reached_at_estimate: string | null };
  calibration_notes: string | null;
  data_mode: "live" | "bundled";
  ci_level: number;
  data_vintage: string | null;
  dataset_generated_at: string | null;
  sources_count: number;
  precision: {
    method: string;
    weights: Record<string, number> | null;
    draws: number | null;
    shared_uncertainty_floor: number | null;
    applied_floor: string | null;
    weighted_sd: number | null;
    growth_check: {
      vital_growth_per_year: number;
      vital_growth_rate: number;
      implied_annual_growth: number;
      delta_vs_anchor_percent: number;
    };
    caveat: string;
  };
}

export interface StateRow {
  state_code: string;
  state_name: string;
  capital: string | null;
  geopolitical_zone: string;
  population_estimate: number;
  annual_growth_rate: number;
  fertility_rate: number | null;
  median_age: number | null;
  land_area_km2: number | null;
  density_per_km2: number | null;
  share_of_national: number;
  census_2006_population: number | null;
  projection_2022_population: number | null;
  source_tag: string | null;
  growth_source: string | null;
  net_per_second: number;
  anchor_timestamp: string | null;
  live_population: number | null;
  updated_at: string | null;
}

export interface StatesPayload {
  server_utc: string;
  national_population: number;
  national_live_population: number | null;
  national_net_per_second: number | null;
  count: number;
  states: StateRow[];
}

export interface Zone {
  zone: string;
  population: number;
  share_of_national: number;
  states: number;
  growth_rate_weighted: number;
  net_per_second: number;
  avg_density: number | null;
  avg_median_age: number | null;
}

export interface NewsItem {
  id: number;
  headline: string;
  source_name: string;
  source_url: string;
  published_at: string | null;
  metric_category: string | null;
  agency: string | null;
  extracted_value: number | null;
  ai_summary: string;
  credibility_score: number | null;
  is_verified: boolean;
  trust_tier: string | null;
  extraction_engine: string | null;
}

export interface NewsPageData {
  total: number;
  page: number;
  page_size: number;
  items: NewsItem[];
  data_mode: "live" | "bundled";
}

export interface EnsembleMember {
  key: string;
  label: string;
  value: number;
  weight: number;
  contribution: number;
  as_of: string;
  source: string;
  url: string;
  method: string;
  variance_note: string;
  license: string;
  tier: string;
  raw_value: number | null;
  sd_relative: number;
  annual_growth_pct: number;
  sd: number;
}

export interface ReferencePoint {
  key: string;
  label: string;
  value: number;
  as_of: string;
  publisher: string;
  url: string;
  tier: string;
  note: string;
}

export interface Methodology {
  formula: string;
  velocity_formula: string;
  live_formula: string;
  weights: Record<string, number>;
  members: EnsembleMember[];
  anchor_population: number;
  anchor_timestamp: string;
  ci_low: number | null;
  ci_high: number | null;
  ci_level: number;
  weighted_sd: number;
  confidence_margin: number;
  confidence_method: string;
  vital_assumptions: {
    births: number;
    deaths: number;
    net_migration: number;
    year: number;
    as_of: string;
    notes: string;
    sources: { label: string; url: string }[];
  };
  state_allocation_method: string;
  guardrails: string[];
  verification_policy: string;
  ai_extraction_schema: Record<string, string>;
  sync_cadence: Record<string, string>;
  source_links: { label: string; url: string; as_of?: string; tier?: string }[];
  dataset: {
    calibration: { schema_version: string; generated_at: string; members: number; notes: string };
    states: { count: number; generated_at: string; source: Record<string, string> };
    vital: { year: number; as_of: string; source: string; url: string };
  };
  reference_points: ReferencePoint[];
  precision_ceiling: string;
}

export interface SourceStatus {
  source_name: string;
  status: string;
  records_ingested: number;
  latency_ms: number | null;
  message: string | null;
  fetched_at: string;
}

export interface CalibrationAudit {
  id: number;
  previous_anchor: number | null;
  new_anchor: number | null;
  delta: number | null;
  actor: string;
  reason: string | null;
  created_at: string;
}
