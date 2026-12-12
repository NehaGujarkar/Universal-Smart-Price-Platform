import React from "react";
import { Award, CheckCircle2, ExternalLink, XCircle } from "lucide-react";
import { formatINR } from "../api/client";
import type { RetailerOfferComparisonItem } from "../types";
import { DataSourceBadge } from "./DataSourceBadge";

interface Props {
  items: RetailerOfferComparisonItem[];
  bestDealId?: number;
}

export const PriceComparisonTable: React.FC<Props> = ({ items, bestDealId }) => {
  return (
    <div className="space-y-4">
      {items.map((item) => {
        const isBest = item.retailer_product_id === bestDealId;
        return (
          <div
            key={item.retailer_product_id}
            className={`rounded-xl border p-5 transition ${
              isBest
                ? "border-emerald-400 bg-emerald-50/40 ring-1 ring-emerald-300"
                : "border-slate-200 bg-white"
            }`}
          >
            <div className="flex flex-col justify-between gap-4 md:flex-row md:items-center">
              <div className="space-y-1">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="text-lg font-bold text-slate-900">{item.retailer_name}</span>
                  {isBest && (
                    <span className="inline-flex items-center gap-1 rounded-full bg-emerald-600 px-2.5 py-0.5 text-xs font-semibold text-white">
                      <Award className="h-3.5 w-3.5" /> Lowest Effective Price
                    </span>
                  )}
                  <DataSourceBadge mode={item.data_source_mode} />
                  <span className="text-xs text-slate-500">
                    Match: {Math.round(item.match_confidence * 100)}%
                  </span>
                </div>
                <p className="text-sm text-slate-600">{item.title_on_retailer}</p>
                <p className="text-xs text-slate-500">
                  SKU: {item.external_sku} • Rating: {item.rating ?? "N/A"} ({item.review_count.toLocaleString()} reviews)
                </p>
              </div>

              <div className="flex flex-col items-start md:items-end gap-1">
                <div className="text-xs text-slate-500 line-through">
                  MRP {formatINR(item.pricing.mrp)}
                </div>
                <div className="text-sm text-slate-700">
                  Listed: <span className="font-semibold">{formatINR(item.pricing.selling_price)}</span>
                </div>
                <div className="text-2xl font-extrabold text-brand-700">
                  {formatINR(item.pricing.effective_price)}
                </div>
                {item.pricing.estimated_monthly_emi && (
                  <div className="text-xs text-indigo-700">
                    Est. EMI: {formatINR(item.pricing.estimated_monthly_emi)}/mo
                  </div>
                )}
                <a
                  href={item.product_url}
                  target="_blank"
                  rel="noreferrer"
                  className="mt-1 inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-slate-800"
                >
                  Visit Store <ExternalLink className="h-3.5 w-3.5" />
                </a>
              </div>
            </div>

            {(item.pricing.applied_offers.length > 0 || item.pricing.ineligible_offers.length > 0) && (
              <div className="mt-4 border-t border-slate-200/80 pt-3 grid grid-cols-1 gap-2 md:grid-cols-2">
                {item.pricing.applied_offers.map((off) => (
                  <div
                    key={off.offer_id}
                    className="flex items-start gap-2 rounded-lg bg-emerald-50 px-3 py-2 text-xs text-emerald-900"
                  >
                    <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600 mt-0.5" />
                    <div>
                      <span className="font-semibold">{off.title}</span> — Saved{" "}
                      {formatINR(off.discount_amount)} ({off.offer_type.replace("_", " ")})
                    </div>
                  </div>
                ))}
                {item.pricing.ineligible_offers.map((off) => (
                  <div
                    key={off.offer_id}
                    className="flex items-start gap-2 rounded-lg bg-slate-50 px-3 py-2 text-xs text-slate-600"
                  >
                    <XCircle className="h-4 w-4 shrink-0 text-slate-400 mt-0.5" />
                    <div>
                      <span className="font-medium">{off.title}</span> (Up to{" "}
                      {formatINR(off.discount_amount)}) — {off.reason}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
};
