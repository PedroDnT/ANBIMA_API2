import { useTranslations } from 'next-intl';
import { Link } from '@/i18n/navigation';

export default function HomePage() {
  const t = useTranslations('home');
  return (
    <div className="flex flex-1 items-center justify-center px-6 py-20">
      <div className="w-full max-w-2xl text-center">
        <div className="mb-6 inline-flex items-center rounded-full border border-blue-500/30 bg-blue-500/10 px-4 py-1.5 text-xs text-blue-400">
          Dados de mercado em tempo real
        </div>
        <h1 className="text-4xl font-bold tracking-tight text-white sm:text-5xl">
          {t('title')}
        </h1>
        <p className="mt-4 text-lg text-zinc-400">
          {t('subtitle')}
        </p>
        <div className="mt-10 flex flex-col items-center gap-3 sm:flex-row sm:justify-center">
          <Link
            href="/dashboard"
            className="inline-flex h-11 items-center justify-center rounded-full bg-blue-600 px-8 text-sm font-medium text-white transition-colors hover:bg-blue-500"
          >
            {t('goToDashboard')} →
          </Link>
          <a
            href="/api/health"
            className="inline-flex h-11 items-center justify-center rounded-full border border-zinc-700 px-6 text-sm text-zinc-400 transition-colors hover:border-zinc-500 hover:text-zinc-200"
          >
            {t('healthCheck')}
          </a>
        </div>
      </div>
    </div>
  );
}
