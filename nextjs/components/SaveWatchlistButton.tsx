'use client';
import { useState } from 'react';
import { useTranslations } from 'next-intl';
import { useAuth } from '@insforge/nextjs';
import { addWatchlistItem } from '@/lib/watchlist';

interface Props {
  sheetId: string;
  publicationDate: string;
  className: string;
}

export function SaveWatchlistButton({ sheetId, publicationDate, className }: Props) {
  const t = useTranslations('dashboard');
  const { isSignedIn } = useAuth();
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  if (!isSignedIn) {
    return <p className="text-xs text-zinc-500">{t('signInToSave')}</p>;
  }

  const handleSave = async () => {
    setSaving(true);
    try {
      await addWatchlistItem({
        label: `${sheetId} — ${className}`,
        sheet_id: sheetId,
        publication_date: publicationDate,
        class_name: className,
      });
      setSaved(true);
      setTimeout(() => setSaved(false), 3000);
    } catch (err) {
      console.error('Failed to save watchlist item', err);
    } finally {
      setSaving(false);
    }
  };

  return (
    <button
      onClick={handleSave}
      disabled={saving || saved}
      className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-500 transition-colors disabled:opacity-60"
    >
      {saved ? t('savedToWatchlist') : saving ? '...' : t('saveWatchlist')}
    </button>
  );
}
