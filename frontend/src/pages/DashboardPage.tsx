import React, { useCallback, useEffect, useState } from "react";
import { Navigate } from "react-router-dom";
import { Bell, Check, Heart, History, Trash2 } from "lucide-react";
import { apiClient, formatINR } from "../api/client";
import { useAuth } from "../context/AuthContext";
import type { DashboardSummary } from "../types";

export const DashboardPage: React.FC = () => {
  const { user, loading: authLoading } = useAuth();
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [loading, setLoading] = useState(true);

  const fetchDashboard = useCallback(async () => {
    setLoading(true);
    try {
      const { data } = await apiClient.get<DashboardSummary>("/dashboard/summary");
      setSummary(data);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (user) {
      fetchDashboard();
    }
  }, [user, fetchDashboard]);

  if (authLoading) return <div className="p-8 text-center text-slate-500">Loading...</div>;
  if (!user) return <Navigate to="/login" replace />;

  const deleteWishlist = async (id: number) => {
    await apiClient.delete(`/wishlist/${id}`);
    fetchDashboard();
  };

  const deleteAlert = async (id: number) => {
    await apiClient.delete(`/alerts/${id}`);
    fetchDashboard();
  };

  const markRead = async (id: number) => {
    await apiClient.patch(`/alerts/notifications/${id}/read`);
    fetchDashboard();
  };

  return (
    <main className="mx-auto max-w-7xl px-4 py-8 sm:px-6 space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold text-slate-900">Your Personal Dashboard</h1>
        <p className="text-sm text-slate-600">
          Track saved products, active target price alerts, notifications, and search history.
        </p>
      </div>

      {loading || !summary ? (
        <div className="text-sm text-slate-500">Loading dashboard data...</div>
      ) : (
        <>
          <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
            <div className="rounded-xl border border-slate-200 bg-white p-4">
              <div className="text-xs text-slate-500">Wishlist Items</div>
              <div className="mt-1 text-2xl font-bold text-slate-900">{summary.wishlist_count}</div>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white p-4">
              <div className="text-xs text-slate-500">Active Price Alerts</div>
              <div className="mt-1 text-2xl font-bold text-slate-900">{summary.active_alerts_count}</div>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white p-4">
              <div className="text-xs text-slate-500">Unread Notifications</div>
              <div className="mt-1 text-2xl font-bold text-brand-600">
                {summary.unread_notifications_count}
              </div>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white p-4">
              <div className="text-xs text-slate-500">Recent Searches</div>
              <div className="mt-1 text-2xl font-bold text-slate-900">
                {summary.recent_searches_count}
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <section className="rounded-xl border border-slate-200 bg-white p-5">
              <h2 className="flex items-center gap-2 text-base font-bold text-slate-900 mb-3">
                <Heart className="h-4 w-4 text-rose-500" /> Wishlist
              </h2>
              {summary.wishlists.length === 0 ? (
                <p className="text-sm text-slate-500">No saved products yet.</p>
              ) : (
                <div className="space-y-3">
                  {summary.wishlists.map((w) => (
                    <div
                      key={w.id}
                      className="flex items-center justify-between rounded-lg border border-slate-100 p-3"
                    >
                      <div>
                        <div className="text-sm font-semibold text-slate-900">
                          {w.canonical_name}
                        </div>
                        <div className="text-xs text-slate-500">
                          {w.variant_name} • Lowest: {formatINR(w.lowest_current_price)}
                        </div>
                      </div>
                      <button
                        onClick={() => deleteWishlist(w.id)}
                        className="text-slate-400 hover:text-rose-600"
                        title="Remove"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </section>

            <section className="rounded-xl border border-slate-200 bg-white p-5">
              <h2 className="flex items-center gap-2 text-base font-bold text-slate-900 mb-3">
                <Bell className="h-4 w-4 text-brand-600" /> Target Price Alerts & Notifications
              </h2>
              {summary.alerts.length === 0 ? (
                <p className="text-sm text-slate-500">No active alerts yet.</p>
              ) : (
                <div className="space-y-2 mb-4">
                  {summary.alerts.map((a) => (
                    <div
                      key={a.id}
                      className="flex items-center justify-between rounded-lg border border-slate-100 p-3"
                    >
                      <div>
                        <div className="text-sm font-semibold text-slate-900">
                          {a.canonical_name} ({a.variant_name})
                        </div>
                        <div className="text-xs text-slate-500">
                          Target: {formatINR(a.target_price)} • Current Lowest:{" "}
                          {formatINR(a.current_lowest_price)}
                        </div>
                      </div>
                      <button
                        onClick={() => deleteAlert(a.id)}
                        className="text-slate-400 hover:text-rose-600"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>
                  ))}
                </div>
              )}

              {summary.notifications.length > 0 && (
                <div className="border-t border-slate-200 pt-3 space-y-2">
                  <div className="text-xs font-semibold uppercase text-slate-500">Notifications</div>
                  {summary.notifications.map((n) => (
                    <div
                      key={n.id}
                      className={`flex items-start justify-between gap-2 rounded-lg p-2.5 text-xs ${
                        n.is_read ? "bg-slate-50 text-slate-600" : "bg-emerald-50 text-emerald-900"
                      }`}
                    >
                      <span>{n.message}</span>
                      {!n.is_read && (
                        <button
                          onClick={() => markRead(n.id)}
                          className="inline-flex items-center gap-1 font-semibold text-emerald-700 hover:underline shrink-0"
                        >
                          <Check className="h-3.5 w-3.5" /> Read
                        </button>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </section>
          </div>

          <section className="rounded-xl border border-slate-200 bg-white p-5">
            <h2 className="flex items-center gap-2 text-base font-bold text-slate-900 mb-3">
              <History className="h-4 w-4 text-slate-600" /> Recent URL Comparisons
            </h2>
            {summary.recent_searches.length === 0 ? (
              <p className="text-sm text-slate-500">No recent searches logged yet.</p>
            ) : (
              <ul className="divide-y divide-slate-100 text-xs">
                {summary.recent_searches.map((s) => (
                  <li key={s.id} className="flex items-center justify-between py-2">
                    <span className="truncate max-w-xl text-slate-700">{s.query_input}</span>
                    <span className="text-slate-400 ml-3 shrink-0">
                      {s.detected_retailer || "unknown"} •{" "}
                      {new Date(s.created_at).toLocaleString("en-IN")}
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </>
      )}
    </main>
  );
};
