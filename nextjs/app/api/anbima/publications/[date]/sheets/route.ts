import { NextResponse } from 'next/server';

const ANBIMA_BASE = process.env.ANBIMA_API_BASE || 'http://127.0.0.1:8000';

export async function GET(
  request: Request,
  { params }: { params: Promise<{ date: string }> }
) {
  try {
    const { date } = await params;
    const url = `${ANBIMA_BASE}/api/v1/publications/${date}/sheets`;
    const res = await fetch(url, { next: { revalidate: 1800 } }); // 30min cache
    const data = await res.json();
    return NextResponse.json(data, { status: res.status });
  } catch {
    return NextResponse.json({ status: 'error', message: 'ANBIMA API unavailable' }, { status: 503 });
  }
}
