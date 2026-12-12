import React, { useMemo } from "react";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { formatINR } from "../api/client";
import type { PriceHistoryResponse } from "../types";

const LINE_COLORS = ["#4f46e5", "#059669", "#d97706", "#e11d48", "#0284c7", "#7c3aed"];

export const PriceHistoryChart: React.FC<{ history: PriceHistoryResponse }> = ({ history }) => {
  const chartData = useMemo(() => {
    const byDate = new Map<string, Record<string, string | number>>();
    for (const s of history.series) {
      for (const pt of s.points) {
        const label = new Date(pt.recorded_at).toLocaleDateString("en-IN", {
          day: "2-digit",
          month: "short",
        });
        const row = byDate.get(label) || { date: label };
        row[s.retailer_name] = parseFloat(pt.selling_price);
        byDate.set(label, row);
      }
    }
    return Array.from(byDate.values());
  }, [history]);

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-base font-bold text-slate-900">Price History Trend</h3>
          <p className="text-xs text-slate-500">
            Historical selling prices across matched retailers
          </p>
        </div>
        <div className="flex gap-4 text-xs">
          <span className="rounded-md bg-emerald-50 px-2.5 py-1 font-medium text-emerald-700">
            Lowest: {formatINR(history.lowest_recorded_price)}
          </span>
          <span className="rounded-md bg-rose-50 px-2.5 py-1 font-medium text-rose-700">
            Highest: {formatINR(history.highest_recorded_price)}
          </span>
        </div>
      </div>

      <div className="h-72 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={chartData} margin={{ top: 5, right: 20, left: 10, bottom: 5 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
            <XAxis dataKey="date" tick={{ fontSize: 12 }} />
            <YAxis
              tick={{ fontSize: 12 }}
              tickFormatter={(v) => `₹${Math.round(v / 1000)}k`}
            />
            <Tooltip formatter={(val: number) => formatINR(val)} />
            <Legend />
            {history.series.map((s, idx) => (
              <Line
                key={s.retailer_slug}
                type="monotone"
                dataKey={s.retailer_name}
                stroke={LINE_COLORS[idx % LINE_COLORS.length]}
                strokeWidth={2.5}
                dot={{ r: 3 }}
                activeDot={{ r: 5 }}
              />
            ))}
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
};
