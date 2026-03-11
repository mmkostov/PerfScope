import { Badge } from "@/components/ui/badge";
import { CheckStatus } from "@/lib/types";

const STATUS_MAP: Record<CheckStatus, { label: string; variant: "secondary" | "warning" | "success" | "destructive" }> = {
  pending: { label: "Pending", variant: "secondary" },
  running: { label: "Running", variant: "warning" },
  done: { label: "Done", variant: "success" },
  failed: { label: "Failed", variant: "destructive" },
};

export function StatusBadge({ status }: { status: CheckStatus }) {
  const config = STATUS_MAP[status];
  return <Badge variant={config.variant}>{config.label}</Badge>;
}
