"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ExternalLink, Loader2 } from "lucide-react";

import { StatusBadge } from "@/components/status-badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { ApiError, createCheck, listChecks } from "@/lib/api";
import { formatBytes, formatDate } from "@/lib/utils";

export default function DashboardPage() {
  const [url, setUrl] = useState("");
  const [formError, setFormError] = useState<string | null>(null);
  const router = useRouter();
  const queryClient = useQueryClient();

  const checksQuery = useQuery({
    queryKey: ["checks"],
    queryFn: () => listChecks(50, 0),
    refetchInterval: 5000,
  });

  const createCheckMutation = useMutation({
    mutationFn: createCheck,
    onSuccess: (created) => {
      setUrl("");
      setFormError(null);
      queryClient.invalidateQueries({ queryKey: ["checks"] });
      router.push(`/checks/${created.id}`);
    },
    onError: (error) => {
      if (error instanceof ApiError) {
        setFormError(error.detail);
        return;
      }
      setFormError("Unable to submit check. Try again.");
    },
  });

  const stats = useMemo(() => {
    const checks = checksQuery.data?.items ?? [];
    const completed = checks.filter((check) => check.status === "done").length;
    const failed = checks.filter((check) => check.status === "failed").length;
    const durations = checks
      .filter((check) => check.result?.response_time_ms !== null && check.result?.response_time_ms !== undefined)
      .map((check) => check.result?.response_time_ms ?? 0);
    const averageResponseMs = durations.length > 0 ? Math.round(durations.reduce((a, b) => a + b, 0) / durations.length) : 0;

    return {
      total: checksQuery.data?.total ?? 0,
      completed,
      failed,
      averageResponseMs,
    };
  }, [checksQuery.data]);

  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!url.trim()) {
      setFormError("URL is required.");
      return;
    }
    createCheckMutation.mutate({ url: url.trim() });
  };

  return (
    <main className="mx-auto flex min-h-screen w-full max-w-6xl flex-col gap-6 px-4 py-8 sm:px-8">
      <section>
        <h1 className="text-3xl font-semibold tracking-tight">PerfScope</h1>
        <p className="mt-2 text-sm text-muted-foreground">
          Submit websites for asynchronous performance checks. Results are fetched by workers and stored in PostgreSQL.
        </p>
      </section>

      <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardHeader>
            <CardTitle className="text-sm text-muted-foreground">Total Checks</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-semibold">{stats.total}</div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle className="text-sm text-muted-foreground">Completed</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-semibold text-emerald-700">{stats.completed}</div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle className="text-sm text-muted-foreground">Failed</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-semibold text-red-700">{stats.failed}</div>
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle className="text-sm text-muted-foreground">Avg Response</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-semibold">{stats.averageResponseMs} ms</div>
          </CardContent>
        </Card>
      </section>

      <Card>
        <CardHeader>
          <CardTitle>New Website Check</CardTitle>
          <CardDescription>Only public HTTP/HTTPS targets are allowed by default.</CardDescription>
        </CardHeader>
        <CardContent>
          <form className="flex flex-col gap-3 sm:flex-row" onSubmit={submit}>
            <Input
              type="url"
              placeholder="https://example.com"
              value={url}
              onChange={(event) => setUrl(event.target.value)}
              disabled={createCheckMutation.isPending}
              required
            />
            <Button type="submit" disabled={createCheckMutation.isPending}>
              {createCheckMutation.isPending ? <Loader2 className="mr-2 size-4 animate-spin" /> : null}
              Start Check
            </Button>
          </form>
          {formError ? <p className="mt-3 text-sm text-red-700">{formError}</p> : null}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Recent Checks</CardTitle>
          <CardDescription>Auto-refreshes every 5 seconds.</CardDescription>
        </CardHeader>
        <CardContent>
          {checksQuery.isLoading ? <p className="text-sm text-muted-foreground">Loading checks...</p> : null}
          {checksQuery.isError ? <p className="text-sm text-red-700">Failed to load checks.</p> : null}
          {!checksQuery.isLoading && (checksQuery.data?.items.length ?? 0) === 0 ? (
            <p className="text-sm text-muted-foreground">No checks submitted yet.</p>
          ) : null}

          {(checksQuery.data?.items.length ?? 0) > 0 ? (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Submitted URL</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead>Response Time</TableHead>
                  <TableHead>Size</TableHead>
                  <TableHead>Created</TableHead>
                  <TableHead className="text-right">Details</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {checksQuery.data?.items.map((check) => (
                  <TableRow key={check.id}>
                    <TableCell className="max-w-[320px] truncate font-medium">{check.submitted_url}</TableCell>
                    <TableCell>
                      <StatusBadge status={check.status} />
                    </TableCell>
                    <TableCell>
                      {check.result?.response_time_ms !== null && check.result?.response_time_ms !== undefined
                        ? `${check.result.response_time_ms} ms`
                        : "-"}
                    </TableCell>
                    <TableCell>{formatBytes(check.result?.content_length ?? null)}</TableCell>
                    <TableCell>{formatDate(check.created_at)}</TableCell>
                    <TableCell className="text-right">
                      <Button asChild variant="outline" size="sm">
                        <Link href={`/checks/${check.id}`}>
                          View
                          <ExternalLink className="ml-2 size-4" />
                        </Link>
                      </Button>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          ) : null}
        </CardContent>
      </Card>
    </main>
  );
}
