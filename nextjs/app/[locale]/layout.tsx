import { NextIntlClientProvider } from 'next-intl';
import { getMessages } from 'next-intl/server';
import { notFound } from 'next/navigation';
import { routing } from '@/i18n/routing';
import { InsforgeProvider } from '@/app/providers';
import { Navbar } from '@/components/Navbar';

export default async function LocaleLayout({
  children,
  params,
}: {
  children: React.ReactNode;
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  if (!routing.locales.includes(locale as 'en' | 'pt')) notFound();
  const messages = await getMessages();
  return (
    <NextIntlClientProvider messages={messages} locale={locale}>
      <InsforgeProvider>
        <div className="flex min-h-screen flex-col bg-zinc-950 text-zinc-100">
          <Navbar />
          <main className="flex-1">{children}</main>
          <footer className="border-t border-zinc-800 py-4 text-center text-xs text-zinc-600">
            ANBIMA Market Dashboard — dados fornecidos pela ANBIMA
          </footer>
        </div>
      </InsforgeProvider>
    </NextIntlClientProvider>
  );
}
