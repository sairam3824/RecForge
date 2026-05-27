"use client";

import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

export function AdminChart({
  data,
  dataKey,
  color,
  title
}: {
  data: Array<Record<string, string | number>>;
  dataKey: string;
  color: string;
  title: string;
}) {
  return (
    <article className="rounded-[2rem] border border-white/80 bg-white/90 p-5 shadow-card">
      <h3 className="font-display text-2xl font-semibold text-ink">{title}</h3>
      <div className="mt-4 h-64">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data}>
            <CartesianGrid strokeDasharray="3 3" stroke="rgba(19,34,56,0.08)" />
            <XAxis dataKey="key" stroke="#132238" />
            <YAxis stroke="#132238" />
            <Tooltip />
            <Bar dataKey={dataKey} fill={color} radius={[10, 10, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </article>
  );
}

