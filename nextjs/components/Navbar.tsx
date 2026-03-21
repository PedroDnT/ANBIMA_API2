'use client';

import { useTranslations, useLocale } from 'next-intl';
import { usePathname, useRouter, Link } from '@/i18n/navigation';
import {
  SignedIn,
  SignedOut,
  SignInButton,
  SignUpButton,
  UserButton,
} from '@insforge/nextjs';
import { useState } from 'react';

export function Navbar() {
  const t = useTranslations('nav');
  const locale = useLocale();
  const router = useRouter();
  const pathname = usePathname();
  const [menuOpen, setMenuOpen] = useState(false);

  const switchLocale = (next: string) => {
    router.replace(pathname, { locale: next });
  };

  return (
    <nav className="sticky top-0 z-50 border-b border-zinc-800 bg-zinc-950 text-zinc-100">
      <div className="mx-auto flex h-14 max-w-7xl items-center justify-between px-4">

        {/* Brand */}
        <Link
          href="/"
          className="flex items-center gap-2 font-semibold text-blue-400 hover:text-blue-300 transition-colors"
        >
          <svg className="h-5 w-5" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
            <path d="M3 3h18v2H3V3zm0 4h12v2H3V7zm0 4h18v2H3v-2zm0 4h12v2H3v-2zm0 4h18v2H3v-2z" />
          </svg>
          {t('brand')}
        </Link>

        {/* Desktop nav links */}
        <div className="hidden items-center gap-6 md:flex">
          <Link
            href="/dashboard"
            className="text-sm text-zinc-300 hover:text-white transition-colors"
          >
            {t('dashboard')}
          </Link>
          <SignedIn>
            <Link
              href="/watchlist"
              className="text-sm text-zinc-300 hover:text-white transition-colors"
            >
              {t('watchlist')}
            </Link>
          </SignedIn>
        </div>

        {/* Right side — language + auth */}
        <div className="hidden items-center gap-3 md:flex">
          {/* Language toggle */}
          <div className="flex overflow-hidden rounded-md border border-zinc-700 text-xs">
            <button
              onClick={() => switchLocale('en')}
              className={`px-2.5 py-1 transition-colors ${
                locale === 'en'
                  ? 'bg-blue-600 text-white'
                  : 'text-zinc-400 hover:text-white'
              }`}
            >
              EN
            </button>
            <button
              onClick={() => switchLocale('pt')}
              className={`px-2.5 py-1 transition-colors ${
                locale === 'pt'
                  ? 'bg-blue-600 text-white'
                  : 'text-zinc-400 hover:text-white'
              }`}
            >
              PT
            </button>
          </div>

          {/* Auth buttons */}
          <SignedOut>
            <SignInButton className="rounded-md border border-zinc-600 bg-transparent px-3 py-1.5 text-xs text-zinc-300 transition-colors hover:border-zinc-400 hover:text-white">
              {t('signIn')}
            </SignInButton>
            <SignUpButton className="rounded-md bg-blue-600 px-3 py-1.5 text-xs text-white transition-colors hover:bg-blue-500">
              {t('signUp')}
            </SignUpButton>
          </SignedOut>
          <SignedIn>
            <UserButton />
          </SignedIn>
        </div>

        {/* Mobile hamburger */}
        <button
          className="p-2 text-zinc-400 hover:text-white md:hidden"
          onClick={() => setMenuOpen(!menuOpen)}
          aria-label="Toggle menu"
        >
          <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            {menuOpen ? (
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M6 18L18 6M6 6l12 12"
              />
            ) : (
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M4 6h16M4 12h16M4 18h16"
              />
            )}
          </svg>
        </button>
      </div>

      {/* Mobile menu drawer */}
      {menuOpen && (
        <div className="border-t border-zinc-800 bg-zinc-950 px-4 pb-4 md:hidden">
          <div className="flex flex-col gap-3 pt-3">
            <Link
              href="/dashboard"
              className="text-sm text-zinc-300 hover:text-white transition-colors"
              onClick={() => setMenuOpen(false)}
            >
              {t('dashboard')}
            </Link>
            <SignedIn>
              <Link
                href="/watchlist"
                className="text-sm text-zinc-300 hover:text-white transition-colors"
                onClick={() => setMenuOpen(false)}
              >
                {t('watchlist')}
              </Link>
            </SignedIn>

            {/* Mobile language toggle */}
            <div className="flex items-center gap-2 pt-1">
              <span className="text-xs text-zinc-500">Lang:</span>
              <button
                onClick={() => switchLocale('en')}
                className={`rounded px-2 py-0.5 text-xs transition-colors ${
                  locale === 'en' ? 'bg-blue-600 text-white' : 'text-zinc-400 hover:text-white'
                }`}
              >
                EN
              </button>
              <button
                onClick={() => switchLocale('pt')}
                className={`rounded px-2 py-0.5 text-xs transition-colors ${
                  locale === 'pt' ? 'bg-blue-600 text-white' : 'text-zinc-400 hover:text-white'
                }`}
              >
                PT
              </button>
            </div>

            {/* Mobile auth */}
            <SignedOut>
              <div className="flex gap-2">
                <SignInButton className="rounded border border-zinc-600 px-3 py-1.5 text-xs text-zinc-300 transition-colors hover:border-zinc-400 hover:text-white">
                  {t('signIn')}
                </SignInButton>
                <SignUpButton className="rounded bg-blue-600 px-3 py-1.5 text-xs text-white transition-colors hover:bg-blue-500">
                  {t('signUp')}
                </SignUpButton>
              </div>
            </SignedOut>
            <SignedIn>
              <UserButton />
            </SignedIn>
          </div>
        </div>
      )}
    </nav>
  );
}
