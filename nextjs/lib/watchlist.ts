'use server';
import { createClient } from '@insforge/sdk';
import { auth } from '@insforge/nextjs/server';

const getAuthClient = async () => {
  const { token } = await auth();
  return createClient({
    baseUrl: process.env.NEXT_PUBLIC_INSFORGE_BASE_URL!,
    anonKey: process.env.NEXT_PUBLIC_INSFORGE_ANON_KEY!,
    edgeFunctionToken: token ?? undefined,
  });
};

export interface WatchlistItem {
  id: string;
  user_id: string;
  label: string;
  sheet_id: string;
  publication_date: string | null;
  class_name: string | null;
  created_at: string;
}

export async function getWatchlistItems(): Promise<WatchlistItem[]> {
  const client = await getAuthClient();
  const { data, error } = await client.database
    .from('watchlists')
    .select('*')
    .order('created_at', { ascending: false });
  if (error) throw error;
  return data as WatchlistItem[];
}

export async function addWatchlistItem(item: {
  label: string;
  sheet_id: string;
  publication_date?: string;
  class_name?: string;
}) {
  const client = await getAuthClient();
  const { userId } = await auth();
  const { data, error } = await client.database
    .from('watchlists')
    .insert([{ ...item, user_id: userId }])
    .select();
  if (error) throw error;
  return data;
}

export async function deleteWatchlistItem(id: string) {
  const client = await getAuthClient();
  const { error } = await client.database
    .from('watchlists')
    .delete()
    .eq('id', id);
  if (error) throw error;
}
