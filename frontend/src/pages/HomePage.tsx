import React, { useCallback, useEffect, useState } from "react";
import { BellPlus, Heart, Link2, Loader2, ShieldAlert } from "lucide-react";
import { apiClient, formatINR } from "../api/client";
import { OfferCalculator } from "../components/OfferCalculator";
import { PriceComparisonTable } from "../components/PriceComparisonTable";
import { PriceHistoryChart } from "../components/PriceHistoryChart";
import { useAuth } from "../context/AuthContext";
import type {
  CatalogItem,
  ComparisonResponse,
  OfferEligibilityInput,
  PriceHistoryResponse,
} from "../types";

const DEFAULT_ELIGIBILITY: OfferEligibilityInput = {
  bank_name: "HDFC",
  card_type: "CREDIT",
  coupon_code: null,
  has_exchange_device: false,
  exchange_device_value: 0,
  prefer_emi: false,
  emi_tenure_months: null,
  memberships: [],
};

export const HomePage: React.FC = () => {
  const { user } = useAuth();
  const [url, setUrl] = useState("https://www.amazon.in/dp/B0CHX2F5QT");
  const [eligibility, setEligibility] = useState<OfferEligibilityInput>(DEFAULT_ELIGIBILITY);
  const [catalog, setCatalog] = useState<CatalogItem[]>([]);
  const [comparison, setComparison] = useState<ComparisonResponse | null>(null);
  const [history, setHistory] = useState<PriceHistoryResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [actionMessage, setActionMessage] = useState<string | null>(null);
  const [targetPrice, setTargetPrice] = useState("");

  useEffect(() => {
    apiClient
      .get<CatalogItem[]>("/products")
      .then((res) => setCatalog(res.data))
      .catch(() => {});
  }, []);

  const runComparison = useCallback(
    async (targetUrl: string, elig: OfferEligibilityInput) => {
      setLoading(true);
      setError(null);
      setActionMessage(null);
      try {
        const { data } = await apiClient.post<ComparisonResponse>("/compare/url", {
          url: targetUrl,
          eligibility: elig,
        });
        setComparison(data);
        const histRes = await apiClient.get<PriceHistoryResponse>(
          `/products/${data.product.id}/price-history`
        );
        setHistory(histRes.data);
      } catch (err: any) {
        setComparison(null);
        setHistory(null);
        setError(err?.response?.data?.detail || "Unable to compare this product URL.");
      } finally {
        setLoading(false);
      }
    },
    []
  );

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!url.trim()) return;
    runComparison(url.trim(), eligibility);
  };

  const handleAddWishlist = async () => {
    if (!comparison) return;
    if (!user) {
      setActionMessage("Please sign in to save products to your wishlist.");
      return;
    }
    try {
      await apiClient.post("/wishlist", { product_variant_id: comparison.product.id });
      setActionMessage("Added to your wishlist!");
    } catch (err: any) {
      setActionMessage(err?.response?.data?.detail || "Could not add to wishlist.");
    }
  };

  const handleCreateAlert = async () => {
    if (!comparison) return;
    if (!user) {
      setActionMessage("Please sign in to create target price alerts.");
      return;
    }
    const numeric = parseFloat(targetPrice);
    if (!numeric || numeric <= 0) {
      setActionMessage("Enter a valid target price in INR.");
      return;
    }
    try {
      await apiClient.post("/alerts", {
        product_variant_id: comparison.product.id,
        target_price: numeric,
      });
      setActionMessage(`Price alert set for ${formatINR(numeric)}! Check Dashboard for notifications.`);
      setTargetPrice("");
    } catch (err: any) {
      setActionMessage(err?.response?.data?.detail || "Could not create alert.");
    }
  };

  return (
    <main className="mx-auto max-w-7xl px-4 py-8 sm:px-6 space-y-6">
      <section className="rounded-2xl bg-gradient-to-br from-brand-900 via-brand-700 to-indigo-600 p-6 sm:p-8 text-white shadow-lg">
        <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight">
          Universal Smart Price Comparison Platform
        </h1>
        <p className="mt-2 max-w-2xl text-sm sm:text-base text-indigo-100">
          Paste any product URL from Amazon India, Flipkart, Croma, Reliance Digital, Myntra, or
          Ajio to calculate the true lowest effective price after bank offers, coupons, exchange,
          and EMI.
        </p>

        <form onSubmit={handleSubmit} className="mt-5 flex flex-col gap-3 sm:flex-row">
          <div className="relative flex-1">
            <Link2 className="pointer-events-none absolute left-3.5 top-3.5 h-4 w-4 text-slate-400" />
            <input
              type="url"
              required
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              placeholder="https://www.amazon.in/dp/B0CHX2F5QT"
              className="w-full rounded-xl bg-white py-3 pl-10 pr-4 text-sm text-slate-900 placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-indigo-300"
            />
          </div>
          <button
            type="submit"
            disabled={loading}
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-emerald-500 px-6 py-3 text-sm font-bold text-slate-950 hover:bg-emerald-400 disabled:opacity-60"
          >
            {loading && <Loader2 className="h-4 w-4 animate-spin" />}
            Compare Prices
          </button>
        </form>

        {catalog.length > 0 && (
          <div className="mt-4 flex flex-wrap items-center gap-2 text-xs text-indigo-100">
            <span className="font-semibold">Try sample URLs:</span>
            {catalog.map((item) =>
              item.sample_url ? (
                <button
                  key={item.product_variant_id}
                  type="button"
                  onClick={() => {
                    setUrl(item.sample_url!);
                    runComparison(item.sample_url!, eligibility);
                  }}
                  className="rounded-full bg-white/15 px-3 py-1 hover:bg-white/25 transition"
                >
                  {item.canonical_name} ({item.retailer_count} stores)
                </button>
              ) : null
            )}
          </div>
        )}
      </section>

      <OfferCalculator
        value={eligibility}
        onChange={(next) => {
          setEligibility(next);
          if (comparison) {
            runComparison(url, next);
          }
        }}
      />

      {error && (
        <div className="flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">
          <ShieldAlert className="h-5 w-5 shrink-0 text-rose-600" />
          <span>{error}</span>
        </div>
      )}

      {comparison && (
        <section className="space-y-6">
          <div className="rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-xs text-amber-900">
            {comparison.data_notice} {comparison.cached ? "(Served from cache)" : ""}
          </div>

          <div className="flex flex-col gap-4 rounded-xl border border-slate-200 bg-white p-5 shadow-sm md:flex-row md:items-center md:justify-between">
            <div className="flex items-center gap-4">
              {comparison.product.image_url && (
                <img
                  src={comparison.product.image_url}
                  alt={comparison.product.canonical_name}
                  className="h-20 w-20 rounded-lg object-cover border border-slate-200"
                />
              )}
              <div>
                <span className="text-xs font-semibold uppercase tracking-wider text-brand-600">
                  {comparison.product.brand} • {comparison.product.category}
                </span>
                <h2 className="text-xl font-bold text-slate-900">
                  {comparison.product.canonical_name}
                </h2>
                <p className="text-sm text-slate-600">{comparison.product.variant_name}</p>
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <button
                onClick={handleAddWishlist}
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-100"
              >
                <Heart className="h-4 w-4 text-rose-500" /> Save to Wishlist
              </button>
              <div className="flex items-center gap-1.5">
                <input
                  type="number"
                  placeholder="Target Rs"
                  value={targetPrice}
                  onChange={(e) => setTargetPrice(e.target.value)}
                  className="w-28 rounded-lg border border-slate-300 px-2.5 py-2 text-xs"
                />
                <button
                  onClick={handleCreateAlert}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-brand-700"
                >
                  <BellPlus className="h-4 w-4" /> Set Alert
                </button>
              </div>
            </div>
          </div>

          {actionMessage && (
            <div className="rounded-lg bg-indigo-50 px-4 py-2.5 text-sm text-indigo-800 border border-indigo-200">
              {actionMessage}
            </div>
          )}

          <PriceComparisonTable
            items={comparison.comparisons}
            bestDealId={comparison.best_deal?.retailer_product_id}
          />

          {history && <PriceHistoryChart history={history} />}
        </section>
      )}
    </main>
  );
};
