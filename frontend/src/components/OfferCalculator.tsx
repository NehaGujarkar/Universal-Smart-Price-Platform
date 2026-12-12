import React from "react";
import type { OfferEligibilityInput } from "../types";

interface Props {
  value: OfferEligibilityInput;
  onChange: (next: OfferEligibilityInput) => void;
}

const BANKS = ["", "HDFC", "ICICI", "SBI", "Axis"];
const CARD_TYPES = ["", "CREDIT", "DEBIT", "UPI"];

export const OfferCalculator: React.FC<Props> = ({ value, onChange }) => {
  const toggleMembership = (name: string) => {
    const exists = value.memberships.includes(name);
    const next = exists
      ? value.memberships.filter((m) => m !== name)
      : [...value.memberships, name];
    onChange({ ...value, memberships: next });
  };

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <h3 className="text-sm font-semibold text-slate-900 mb-3">
        Personalize Offers & Effective Price Calculator
      </h3>
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <div>
          <label className="block text-xs font-medium text-slate-600 mb-1">Bank</label>
          <select
            value={value.bank_name || ""}
            onChange={(e) => onChange({ ...value, bank_name: e.target.value || null })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            {BANKS.map((b) => (
              <option key={b} value={b}>
                {b || "Any / No Bank Card"}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-xs font-medium text-slate-600 mb-1">Payment Mode</label>
          <select
            value={value.card_type || ""}
            onChange={(e) => onChange({ ...value, card_type: e.target.value || null })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            {CARD_TYPES.map((t) => (
              <option key={t} value={t}>
                {t || "Select Card / UPI"}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-xs font-medium text-slate-600 mb-1">Coupon Code</label>
          <input
            type="text"
            placeholder="e.g. SAVE1000, MYNTRA10"
            value={value.coupon_code || ""}
            onChange={(e) => onChange({ ...value, coupon_code: e.target.value || null })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
        </div>

        <div>
          <label className="block text-xs font-medium text-slate-600 mb-1">
            Exchange Value (Rs)
          </label>
          <input
            type="number"
            min={0}
            step={500}
            value={value.exchange_device_value}
            onChange={(e) => {
              const val = Math.max(0, Number(e.target.value) || 0);
              onChange({
                ...value,
                has_exchange_device: val > 0,
                exchange_device_value: val,
              });
            }}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
        </div>
      </div>

      <div className="mt-3 flex flex-wrap items-center gap-4 text-xs text-slate-700">
        <label className="inline-flex items-center gap-1.5 cursor-pointer">
          <input
            type="checkbox"
            checked={value.prefer_emi}
            onChange={(e) =>
              onChange({
                ...value,
                prefer_emi: e.target.checked,
                emi_tenure_months: e.target.checked ? 6 : null,
              })
            }
          />
          Prefer 6-Month EMI
        </label>

        <label className="inline-flex items-center gap-1.5 cursor-pointer">
          <input
            type="checkbox"
            checked={value.memberships.includes("Amazon Prime")}
            onChange={() => toggleMembership("Amazon Prime")}
          />
          Amazon Prime
        </label>

        <label className="inline-flex items-center gap-1.5 cursor-pointer">
          <input
            type="checkbox"
            checked={value.memberships.includes("Flipkart Plus")}
            onChange={() => toggleMembership("Flipkart Plus")}
          />
          Flipkart Plus
        </label>
      </div>
    </div>
  );
};
