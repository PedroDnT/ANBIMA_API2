'use client';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Cell,
} from 'recharts';

interface GrowthItem {
  class: string;
  absolute_growth: number;
  percent_growth: number;
  start_value: number;
  end_value: number;
}

interface Props {
  data: GrowthItem[];
}

const CustomTooltip = ({
  active,
  payload,
}: {
  active?: boolean;
  payload?: Array<{ payload: GrowthItem }>;
}) => {
  if (active && payload?.length) {
    const d = payload[0].payload;
    return (
      <div className="rounded-lg border border-zinc-700 bg-zinc-900 p-3 text-xs shadow-xl">
        <p className="font-semibold text-zinc-100">{d.class}</p>
        <p className="mt-1 text-zinc-400">
          Abs: <span className="text-blue-400">{d.absolute_growth?.toLocaleString()}</span>
        </p>
        <p className="text-zinc-400">
          %:{' '}
          <span className={d.percent_growth >= 0 ? 'text-emerald-400' : 'text-red-400'}>
            {d.percent_growth?.toFixed(2)}%
          </span>
        </p>
      </div>
    );
  }
  return null;
};

export function GrowthChart({ data }: Props) {
  const sorted = [...data]
    .sort((a, b) => b.absolute_growth - a.absolute_growth)
    .slice(0, 15);

  return (
    <ResponsiveContainer width="100%" height={320}>
      <BarChart
        data={sorted}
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
        <Bar dataKey="absolute_growth" radius={[0, 4, 4, 0]}>
          {sorted.map((entry, i) => (
            <Cell key={i} fill={entry.absolute_growth >= 0 ? '#3b82f6' : '#ef4444'} />
          ))}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}
