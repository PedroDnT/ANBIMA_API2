'use client';
import { useState, useEffect, useCallback } from 'react';
import { useTranslations } from 'next-intl';
import { useAuth } from '@insforge/nextjs';
import { GrowthChart } from '@/components/charts/GrowthChart';
import { RankingChart } from '@/components/charts/RankingChart';
import { TimeSeriesChart } from '@/components/charts/TimeSeriesChart';
import { ChartCard } from '@/components/ChartCard';

interface Publication {
  id: string;
  title: string;
  published_at: string;
}

interface Sheet {
  index: number;
  name: string;
}

interface GrowthItem {
  class: string;
  absolute_growth: number;
  percent_growth: number;
  start_value: number;
  end_value: number;
}

interface RankingItem {
  rank: number;
  class: string;
  latest_value: number;
}

interface SeriesPoint {
  period: string;
  value: number;
}

export default function DashboardPage() {
  const t = useTranslations('dashboard');
  const { isSignedIn } = useAuth();

  const [publications, setPublications] = useState<Publication[]>([]);
  const [sheets, setSheets] = useState<Sheet[]>([]);
  const [growthData, setGrowthData] = useState<GrowthItem[]>([]);
  const [rankingData, setRankingData] = useState<RankingItem[]>([]);
  const [seriesData, setSeriesData] = useState<SeriesPoint[]>([]);

  const [selectedDate, setSelectedDate] = useState('');
  const [selectedSheet, setSelectedSheet] = useState('');
  const [selectedClass, setSelectedClass] = useState('');

  const [loadingPubs, setLoadingPubs] = useState(true);
  const [loadingSheets, setLoadingSheets] = useState(false);
  const [loadingCharts, setLoadingCharts] = useState(false);
  const [error, setError] = useState('');
  const [savedMsg, setSavedMsg] = useState('');

  // Load publications on mount
  useEffect(() => {
    fetch('/api/anbima/publications')
      .then((r) => r.json())
      .then((d) => {
        if (d.status === 'success') {
          const pubs: Publication[] = d.data.publications;
          setPublications(pubs);
          if (pubs.length > 0) setSelectedDate(pubs[0].published_at);
        } else {
          setError(t('errorLoading'));
        }
      })
      .catch(() => setError(t('errorLoading')))
      .finally(() => setLoadingPubs(false));
  }, [t]);

  // Load sheets when date changes
  useEffect(() => {
    if (!selectedDate) return;
    setLoadingSheets(true);
    setSheets([]);
    setSelectedSheet('');
    fetch(`/api/anbima/publications/${selectedDate}/sheets`)
      .then((r) => r.json())
      .then((d) => {
        if (d.status === 'success') {
          const s: Sheet[] = d.data.sheets;
          setSheets(s);
          if (s.length > 0) setSelectedSheet(s[0].name);
        }
      })
      .catch(() => setError(t('errorLoading')))
      .finally(() => setLoadingSheets(false));
  }, [selectedDate, t]);

  // Load chart data when sheet changes
  const loadChartData = useCallback(async () => {
    if (!selectedDate || !selectedSheet) return;
    setLoadingCharts(true);
    setError('');
    try {
      const [growthRes, rankingRes] = await Promise.all([
        fetch(
          `/api/anbima/publications/${selectedDate}/sheets/${encodeURIComponent(selectedSheet)}/analysis/growth`,
        ).then((r) => r.json()),
        fetch(
          `/api/anbima/publications/${selectedDate}/sheets/${encodeURIComponent(selectedSheet)}/analysis/ranking`,
        ).then((r) => r.json()),
      ]);
      if (growthRes.status === 'success') {
        const items: GrowthItem[] = growthRes.data.growth;
        setGrowthData(items);
        if (items.length > 0) setSelectedClass(items[0].class);
      }
      if (rankingRes.status === 'success') {
        setRankingData(rankingRes.data.ranking);
      }
    } catch {
      setError(t('errorLoading'));
    } finally {
      setLoadingCharts(false);
    }
  }, [selectedDate, selectedSheet, t]);

  useEffect(() => {
    loadChartData();
  }, [selectedDate, selectedSheet]); // eslint-disable-line react-hooks/exhaustive-deps

  // Load series when class changes
  useEffect(() => {
    if (!selectedDate || !selectedSheet || !selectedClass) return;
    fetch(
      `/api/anbima/publications/${selectedDate}/sheets/${encodeURIComponent(selectedSheet)}/analysis/series?class_name=${encodeURIComponent(selectedClass)}`,
    )
      .then((r) => r.json())
      .then((d) => {
        if (d.status === 'success') setSeriesData(d.data.series);
      })
      .catch(() => {});
  }, [selectedDate, selectedSheet, selectedClass]);

  const handleSaveWatchlist = () => {
    if (!isSignedIn) return;
    setSavedMsg(t('savedToWatchlist'));
    setTimeout(() => setSavedMsg(''), 2000);
  };

  const selectClass =
    'w-full rounded-lg border border-zinc-700 bg-zinc-800 px-3 py-2 text-sm text-zinc-100 focus:border-blue-500 focus:outline-none';
  const labelClass = 'block text-xs font-medium text-zinc-400 mb-1.5';

  return (
    <div className="mx-auto max-w-7xl px-4 py-8">
      {/* Header */}
      <div className="mb-8 flex flex-wrap items-center justify-between gap-4">
        <h1 className="text-2xl font-bold text-zinc-100">{t('title')}</h1>
        {isSignedIn && selectedSheet && (
          <button
            onClick={handleSaveWatchlist}
            className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-blue-500"
          >
            {savedMsg || t('saveWatchlist')}
          </button>
        )}
        {!isSignedIn && selectedSheet && (
          <p className="text-xs text-zinc-500">{t('signInToSave')}</p>
        )}
      </div>

      {/* Selectors */}
      <div className="mb-8 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <div>
          <label className={labelClass}>{t('selectPublication')}</label>
          {loadingPubs ? (
            <div className="text-sm text-zinc-500">{t('loadingPublications')}</div>
          ) : (
            <select
              className={selectClass}
              value={selectedDate}
              onChange={(e) => setSelectedDate(e.target.value)}
            >
              {publications.map((p) => (
                <option key={p.id} value={p.published_at}>
                  {p.published_at} — {p.title}
                </option>
              ))}
            </select>
          )}
        </div>
        <div>
          <label className={labelClass}>{t('selectSheet')}</label>
          {loadingSheets ? (
            <div className="text-sm text-zinc-500">{t('loadingSheets')}</div>
          ) : (
            <select
              className={selectClass}
              value={selectedSheet}
              onChange={(e) => setSelectedSheet(e.target.value)}
            >
              {sheets.map((s) => (
                <option key={s.index} value={s.name}>
                  {s.name}
                </option>
              ))}
            </select>
          )}
        </div>
        <div>
          <label className={labelClass}>{t('selectClass')}</label>
          <select
            className={selectClass}
            value={selectedClass}
            onChange={(e) => setSelectedClass(e.target.value)}
          >
            {growthData.map((g) => (
              <option key={g.class} value={g.class}>
                {g.class}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Error */}
      {error && (
        <div className="mb-6 rounded-lg border border-red-800 bg-red-950 px-4 py-3 text-sm text-red-400">
          {error}
        </div>
      )}

      {/* Loading state */}
      {loadingCharts && (
        <div className="mb-6 text-sm text-zinc-500">{t('loadingData')}</div>
      )}

      {/* Charts grid */}
      {!loadingCharts && growthData.length > 0 && (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <ChartCard title={t('growth')}>
            <GrowthChart data={growthData} />
          </ChartCard>
          <ChartCard title={t('ranking')}>
            <RankingChart data={rankingData} />
          </ChartCard>
          {seriesData.length > 0 && (
            <ChartCard
              title={`${t('timeSeries')} — ${selectedClass}`}
              className="lg:col-span-2"
            >
              <TimeSeriesChart data={seriesData} />
            </ChartCard>
          )}
        </div>
      )}

      {/* Empty state */}
      {!loadingCharts && !loadingPubs && growthData.length === 0 && !error && (
        <div className="rounded-xl border border-zinc-800 bg-zinc-900 p-16 text-center">
          <p className="text-zinc-500">{t('noSheets')}</p>
        </div>
      )}
    </div>
  );
}
