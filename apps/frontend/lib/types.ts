export type CheckStatus = "pending" | "running" | "done" | "failed";

export interface CheckResult {
  id: number;
  check_id: string;
  final_url: string;
  status_code: number | null;
  response_time_ms: number | null;
  content_length: number | null;
  redirect_count: number;
  tls_version: string | null;
  server_header: string | null;
  raw_headers: Record<string, string> | null;
  checked_at: string;
}

export interface Check {
  id: string;
  submitted_url: string;
  normalized_url: string;
  status: CheckStatus;
  created_at: string;
  updated_at: string;
  started_at: string | null;
  completed_at: string | null;
  error_message: string | null;
  result: CheckResult | null;
}

export interface ChecksListResponse {
  items: Check[];
  total: number;
}

export interface CreateCheckRequest {
  url: string;
}
