import { getTranslations } from 'next-intl/server';
import { getWatchlistItems } from '@/lib/watchlist';
import { Link } from '@/i18n/navigation';
import { auth } from '@insforge/nextjs/server';
import { WatchlistCard } from '@/components/WatchlistCard';

export default async function WatchlistPage() {
  const t = await getTranslations('watchlist');

  let items: Awaited<ReturnType<typeof getWatchlistItems>> = [];
  let isAuthed = false;

  try {
    const { userId } = await auth();
    if (userId) {
      isAuthed = true;
      items = await getWatchlistItems();
    }
  } catch {
    isAuthed = false;
  }

  if (!isAuthed) {
    return (
      <div className="flex min-h-64 items-center justify-center px-4 py-20">
        <div className="text-center">
          <p className="text-zinc-400">{t('signInRequired')}</p>
        </div>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-4xl px-4 py-8">
      <h1 className="mb-8 text-2xl font-bold text-zinc-100">{t('title')}</h1>

      {items.length === 0 ? (
        <div className="rounded-xl border border-zinc-800 bg-zinc-900 p-16 text-center">
          <p className="text-zinc-400">{t('empty')}</p>
          <p className="mt-2 text-sm text-zinc-600">{t('emptyHint')}</p>
          <Link
            href="/dashboard"
            className="mt-6 inline-flex items-center rounded-lg bg-blue-600 px-4 py-2 text-sm text-white hover:bg-blue-500"
          >
            Go to Dashboard
          </Link>
        </div>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2">
          {items.map((item) => (
            <WatchlistCard
              key={item.id}
              item={item}
              viewLabel={t('viewInDashboard')}
              deleteLabel={t('delete')}
              savedOnLabel={t('savedOn')}
            />
          ))}
        </div>
      )}
    </div>
  );
}
