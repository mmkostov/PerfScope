import { Check, ChecksListResponse, CreateCheckRequest } from "@/lib/types";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "/api";

class ApiError extends Error {
  status: number;
  detail: string;

  constructor(status: number, detail: string) {
    super(detail);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
  }
}

async function apiFetch<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(options?.headers ?? {}),
    },
  });

  if (!response.ok) {
    const data = (await response.json().catch(() => ({}))) as { detail?: string };
    throw new ApiError(response.status, data.detail ?? `Request failed with status ${response.status}`);
  }

  return (await response.json()) as T;
}

export async function listChecks(limit = 25, offset = 0): Promise<ChecksListResponse> {
  return apiFetch<ChecksListResponse>(`/checks?limit=${limit}&offset=${offset}`);
}

export async function getCheck(id: string): Promise<Check> {
  return apiFetch<Check>(`/checks/${id}`);
}

export async function createCheck(payload: CreateCheckRequest): Promise<Check> {
  return apiFetch<Check>("/checks", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export { ApiError };
