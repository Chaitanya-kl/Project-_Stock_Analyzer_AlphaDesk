import { ReactNode } from "react";
import { Card } from "./Card";

export function EmptyState({ icon, title, description, action }: { icon?: ReactNode; title: string; description?: string; action?: ReactNode }) {
  return (
    <Card className="flex flex-col items-center justify-center gap-2 px-6 py-14 text-center">
      {icon && <div className="mb-1 text-[var(--text-muted)]">{icon}</div>}
      <p className="text-sm font-medium text-[var(--text-primary)]">{title}</p>
      {description && <p className="max-w-sm text-sm text-[var(--text-muted)]">{description}</p>}
      {action && <div className="mt-3">{action}</div>}
    </Card>
  );
}

export function ErrorState({ title = "Something went wrong", description }: { title?: string; description?: string }) {
  return (
    <Card className="flex flex-col items-center justify-center gap-2 border-[color-mix(in_srgb,var(--status-critical)_40%,transparent)] px-6 py-14 text-center">
      <p className="text-sm font-medium" style={{ color: "var(--status-critical)" }}>
        {title}
      </p>
      {description && <p className="max-w-md text-sm text-[var(--text-muted)]">{description}</p>}
    </Card>
  );
}
