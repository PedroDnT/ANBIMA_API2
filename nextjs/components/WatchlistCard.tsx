'use client';
import { useState } from 'react';
import { useRouter, Link } from '@/i18n/navigation';
import { deleteWatchlistItem, WatchlistItem } from '@/lib/watchlist';

interface Props {
  item: WatchlistItem;
  viewLabel: string;
  deleteLabel: string;
  savedOnLabel: string;
}

export function WatchlistCard({ item, viewLabel, deleteLabel, savedOnLabel }: Props) {
  const [deleting, setDeleting] = useState(false);
  const router = useRouter();

  const handleDelete = async () => {
    setDeleting(true);
    try {
      await deleteWatchlistItem(item.id);
      router.refresh();
    } catch {
      setDeleting(false);
    }
  };

  const dashboardHref =
    item.publication_date && item.sheet_id
      ? `/dashboard?date=${item.publication_date}&sheet=${encodeURIComponent(item.sheet_id)}${
          item.class_name ? `&class=${encodeURIComponent(item.class_name)}` : ''
        }`
      : '/dashboard';

  return (
    <div className="rounded-xl border border-zinc-800 bg-zinc-900 p-5">
      <div className="flex items-start justify-between gap-2">
        <h3 className="truncate font-medium text-zinc-100">{item.label}</h3>
        <button
          onClick={handleDelete}
          disabled={deleting}
          className="shrink-0 rounded-md px-2 py-1 text-xs text-zinc-500 hover:bg-zinc-800 hover:text-red-400 transition-colors disabled:opacity-40"
        >
          {deleteLabel}
        </button>
      </div>
      <div className="mt-3 space-y-1 text-xs text-zinc-500">
        {item.publication_date && <p>📅 {item.publication_date}</p>}
        {item.sheet_id && <p>📊 {item.sheet_id}</p>}
        {item.class_name && <p>🏷 {item.class_name}</p>}
        <p>
          {savedOnLabel}: {new Date(item.created_at).toLocaleDateString()}
        </p>
      </div>
      <Link
        href={dashboardHref}
        className="mt-4 inline-flex items-center text-xs text-blue-400 hover:text-blue-300"
      >
        {viewLabel} →
      </Link>
    </div>
  );
}
