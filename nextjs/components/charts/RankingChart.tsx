'use client';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from 'recharts';

interface RankingItem {
  rank: number;
  class: string;
  latest_value: number;
}

interface Props {
  data: RankingItem[];
}

const CustomTooltip = ({
  active,
  payload,
}: {
  active?: boolean;
  payload?: Array<{ payload: RankingItem }>;
}) => {
  if (active && payload?.length) {
    const d = payload[0].payload;
    return (
      <div className="rounded-lg border border-zinc-700 bg-zinc-900 p-3 text-xs shadow-xl">
        <p className="font-semibold text-zinc-100">
          #{d.rank} {d.class}
        </p>
        <p className="mt-1 text-zinc-400">
          Value: <span className="text-blue-400">{d.latest_value?.toLocaleString()}</span>
        </p>
      </div>
    );
  }
  return null;
};

export function RankingChart({ data }: Props) {
  const top = [...data].slice(0, 10);

  return (
    <ResponsiveContainer width="100%" height={300}>
      <BarChart
        data={top}
        layout="vertical"
        margin={{ left: 8, right: 24, top: 8, bottom: 8 }}
      >
        <CartesianGrid strokeDasharray="3 3" stroke="#27272a" horizontal={false} />
        <XAxis
          type="number"
          tick={{ fill: '#71717a', fontSize: 11 }}
          axisLine={false}
          tickLine={false}
        />
        <YAxis
          type="category"
          dataKey="class"
          width={110}
          tick={{ fill: '#a1a1aa', fontSize: 11 }}
          axisLine={false}
          tickLine={false}
        />
        <Tooltip content={<CustomTooltip />} cursor={{ fill: 'rgba(59,130,246,0.08)' }} />
        <Bar dataKey="latest_value" fill="#6366f1" radius={[0, 4, 4, 0]} />
      </BarChart>
    </ResponsiveContainer>
  );
}
