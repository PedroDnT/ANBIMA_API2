import { NextResponse } from 'next/server';

const ANBIMA_BASE = process.env.ANBIMA_API_BASE || 'http://127.0.0.1:8000';

export async function GET(
  request: Request,
  { params }: { params: Promise<{ date: string; sheetId: string; type: string }> }
) {
  try {
    const { date, sheetId, type } = await params;
    const { searchParams } = new URL(request.url);
    const query = searchParams.toString();
    const url = `${ANBIMA_BASE}/api/v1/publications/${date}/sheets/${sheetId}/analysis/${type}${query ? `?${query}` : ''}`;
    const res = await fetch(url, { next: { revalidate: 1800 } });
    const data = await res.json();
    return NextResponse.json(data, { status: res.status });
  } catch {
    return NextResponse.json({ status: 'error', message: 'ANBIMA API unavailable' }, { status: 503 });
  }
}
