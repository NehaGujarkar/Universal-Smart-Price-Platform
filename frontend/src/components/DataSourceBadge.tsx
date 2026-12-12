import React from "react";

export const DataSourceBadge: React.FC<{ mode: string }> = ({ mode }) => {
  const isSandbox = mode === "SANDBOX_DEMO";
  return (
    <span
      className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ${
        isSandbox
          ? "bg-amber-100 text-amber-800 border border-amber-200"
          : "bg-emerald-100 text-emerald-800 border border-emerald-200"
      }`}
    >
      {isSandbox ? "Sandbox Demo Data" : mode.replace("_", " ")}
    </span>
  );
};
