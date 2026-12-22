"use client";

import { FormEvent, useEffect, useState } from "react";
import { Star, Trash2 } from "lucide-react";
import { api, ApiError } from "@/lib/api";
import type { WatchlistItem } from "@/lib/types";
import { Card, CardBody, CardHeader } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { EmptyState, ErrorState } from "@/components/ui/EmptyState";
import { Skeleton } from "@/components/ui/Skeleton";

export default function WatchlistPage() {
  const [items, setItems] = useState<WatchlistItem[] | null>(null);
  const [symbol, setSymbol] = useState("");
  const [note, setNote] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const load = () => api.listWatchlist().then(setItems).catch((err) => setLoadError(err instanceof ApiError ? err.message : "Failed to load watchlist."));

  useEffect(() => {
    load();
  }, []);

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!symbol.trim()) return;
    setSubmitting(true);
    setError(null);
    try {
      await api.addWatchlistItem(symbol.trim(), note.trim());
      setSymbol("");
      setNote("");
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to add symbol.");
    } finally {
      setSubmitting(false);
    }
  };

  const remove = async (id: number) => {
    await api.removeWatchlistItem(id);
    await load();
  };

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 className="text-xl font-semibold">Watchlist</h1>
        <p className="text-sm text-[var(--text-muted)]">Symbols you want to keep an eye on, independent of generated ideas.</p>
      </div>

      <Card>
        <CardHeader title="Add a symbol" />
        <CardBody>
          <form onSubmit={onSubmit} className="flex flex-col gap-3 sm:flex-row">
            <input
              value={symbol}
              onChange={(e) => setSymbol(e.target.value)}
              placeholder="e.g. TCS"
              className="w-full rounded-xl border border-[var(--border)] bg-[var(--surface-page)] px-3 py-2 text-sm outline-none focus:border-[var(--accent)] sm:w-40"
            />
            <input
              value={note}
              onChange={(e) => setNote(e.target.value)}
              placeholder="Note (optional)"
              className="w-full flex-1 rounded-xl border border-[var(--border)] bg-[var(--surface-page)] px-3 py-2 text-sm outline-none focus:border-[var(--accent)]"
            />
            <Button type="submit" disabled={submitting}>
              Add
            </Button>
          </form>
          {error && (
            <p className="mt-2 text-xs" style={{ color: "var(--status-critical)" }}>
              {error}
            </p>
          )}
        </CardBody>
      </Card>

      {loadError ? (
        <ErrorState description={loadError} />
      ) : !items ? (
        <Card className="p-5">
          <Skeleton className="h-4 w-48" />
        </Card>
      ) : items.length === 0 ? (
        <EmptyState icon={<Star size={28} />} title="Your watchlist is empty" description="Add a symbol above to start tracking it." />
      ) : (
        <Card>
          <CardBody className="divide-y divide-[var(--border)] p-0">
            {items.map((item) => (
              <div key={item.id} className="flex items-center justify-between gap-3 px-5 py-3">
                <div>
                  <p className="font-medium">{item.symbol}</p>
                  {item.note && <p className="text-xs text-[var(--text-muted)]">{item.note}</p>}
                </div>
                <button onClick={() => remove(item.id)} className="text-[var(--text-muted)] hover:text-[var(--status-critical)]" aria-label={`Remove ${item.symbol}`}>
                  <Trash2 size={16} />
                </button>
              </div>
            ))}
          </CardBody>
        </Card>
      )}
    </div>
  );
}
