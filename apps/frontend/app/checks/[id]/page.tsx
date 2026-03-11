"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { ArrowLeft } from "lucide-react";

import { StatusBadge } from "@/components/status-badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { getCheck } from "@/lib/api";
import { formatBytes, formatDate } from "@/lib/utils";

export default function CheckDetailsPage() {
  const params = useParams<{ id: string }>();
  const checkId = params.id;

  const query = useQuery({
    queryKey: ["check", checkId],
    queryFn: () => getCheck(checkId),
    refetchInterval: (queryContext) => {
      const status = queryContext.state.data?.status;
      if (status === "pending" || status === "running") {
        return 3000;
      }
      return false;
    },
  });

  return (
    <main className="mx-auto flex min-h-screen w-full max-w-5xl flex-col gap-6 px-4 py-8 sm:px-8">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-semibold tracking-tight">Check Details</h1>
          <p className="mt-2 text-sm text-muted-foreground">Check ID: {checkId}</p>
        </div>
        <Button asChild variant="outline">
          <Link href="/">
            <ArrowLeft className="mr-2 size-4" />
            Back
          </Link>
        </Button>
      </div>

      {query.isLoading ? <p className="text-sm text-muted-foreground">Loading check...</p> : null}
      {query.isError ? <p className="text-sm text-red-700">Failed to load check details.</p> : null}

      {query.data ? (
        <>
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-3">
                Status
                <StatusBadge status={query.data.status} />
              </CardTitle>
            </CardHeader>
            <CardContent className="grid gap-3 text-sm sm:grid-cols-2">
              <div>
                <p className="text-muted-foreground">Submitted URL</p>
                <p className="font-medium break-all">{query.data.submitted_url}</p>
              </div>
              <div>
                <p className="text-muted-foreground">Normalized URL</p>
                <p className="font-medium break-all">{query.data.normalized_url}</p>
              </div>
              <div>
                <p className="text-muted-foreground">Created</p>
                <p>{formatDate(query.data.created_at)}</p>
              </div>
              <div>
                <p className="text-muted-foreground">Started</p>
                <p>{formatDate(query.data.started_at)}</p>
              </div>
              <div>
                <p className="text-muted-foreground">Completed</p>
                <p>{formatDate(query.data.completed_at)}</p>
              </div>
              <div>
                <p className="text-muted-foreground">Error</p>
                <p className="text-red-700">{query.data.error_message ?? "-"}</p>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Result Metrics</CardTitle>
            </CardHeader>
            <CardContent className="grid gap-3 text-sm sm:grid-cols-2">
              <Metric label="Final URL" value={query.data.result?.final_url ?? "-"} breakAll />
              <Metric label="HTTP Status" value={query.data.result?.status_code?.toString() ?? "-"} />
              <Metric
                label="Response Time"
                value={
                  query.data.result?.response_time_ms !== null && query.data.result?.response_time_ms !== undefined
                    ? `${query.data.result.response_time_ms} ms`
                    : "-"
                }
              />
              <Metric label="Content Length" value={formatBytes(query.data.result?.content_length ?? null)} />
              <Metric label="Redirect Count" value={query.data.result?.redirect_count?.toString() ?? "-"} />
              <Metric label="TLS Version" value={query.data.result?.tls_version ?? "-"} />
              <Metric label="Server Header" value={query.data.result?.server_header ?? "-"} />
              <Metric label="Checked At" value={formatDate(query.data.result?.checked_at ?? null)} />
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Status Timeline</CardTitle>
            </CardHeader>
            <CardContent>
              <ol className="space-y-3 text-sm">
                <TimelineItem label="Submitted" timestamp={formatDate(query.data.created_at)} />
                <TimelineItem label="Started" timestamp={formatDate(query.data.started_at)} />
                <TimelineItem label="Finished" timestamp={formatDate(query.data.completed_at)} />
              </ol>
            </CardContent>
          </Card>
        </>
      ) : null}
    </main>
  );
}

function Metric({ label, value, breakAll = false }: { label: string; value: string; breakAll?: boolean }) {
  return (
    <div>
      <p className="text-muted-foreground">{label}</p>
      <p className={breakAll ? "break-all font-medium" : "font-medium"}>{value}</p>
    </div>
  );
}

function TimelineItem({ label, timestamp }: { label: string; timestamp: string }) {
  return (
    <li className="flex items-center justify-between rounded-md border border-border bg-background px-4 py-3">
      <span className="font-medium">{label}</span>
      <span className="text-muted-foreground">{timestamp}</span>
    </li>
  );
}
