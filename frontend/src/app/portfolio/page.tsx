"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Briefcase, PlugZap } from "lucide-react";
import { api, ApiError } from "@/lib/api";
import { Card, CardBody, CardHeader } from "@/components/ui/Card";
import { EmptyState, ErrorState } from "@/components/ui/EmptyState";
import { Skeleton } from "@/components/ui/Skeleton";
import { Button } from "@/components/ui/Button";

export default function PortfolioPage() {
  const [review, setReview] = useState<{ broker_connected: boolean; message: string } | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .portfolioReview()
      .then(setReview)
      .catch((err) => setError(err instanceof ApiError ? err.message : "Failed to load portfolio."));
  }, []);

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 className="text-xl font-semibold">Portfolio</h1>
        <p className="text-sm text-[var(--text-muted)]">Holdings, P&amp;L, allocation, and agent hold/trim/exit review.</p>
      </div>

      {error ? (
        <ErrorState description={error} />
      ) : !review ? (
        <Card className="p-6">
          <Skeleton className="h-5 w-64" />
        </Card>
      ) : !review.broker_connected ? (
        <EmptyState
          icon={<Briefcase size={28} />}
          title="No broker connected"
          description={review.message}
          action={
            <Link href="/settings">
              <Button>
                <PlugZap size={16} /> Go to Settings
              </Button>
            </Link>
          }
        />
      ) : (
        <Card>
          <CardHeader title="Holdings" />
          <CardBody>
            <p className="text-sm text-[var(--text-muted)]">Broker connected -- holdings view activates here.</p>
          </CardBody>
        </Card>
      )}
    </div>
  );
}
