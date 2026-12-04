import type { MapValue } from "@/components/PunjabMap";

/** CHAT-62: an assumed usual transport cost, ₹ per quintal, prefilled and editable; not a measured value. */
export const DEFAULT_TRANSPORT = "35.00";

/** The forecast set a plan starts from (GET /forecasts?variety=…), only the fields the map and summaries read. */
export interface OutlookSet {
  origin_date: string;
  methods: { method: string; horizons: { h: number; target_date: string; point_inr_per_quintal: string }[] }[];
  candidate_mandis: { mandi_id: string; name: string; basis_inr_per_quintal: string | null; status: string }[];
}

/** "1234.50" → 123450 paise; money is added in whole paise so nothing is rounded twice. */
export const paise = (s: string) => {
  const [r, p = "0"] = s.split(".");
  const sign = r.startsWith("-") ? -1 : 1;
  return sign * (Math.abs(parseInt(r, 10)) * 100 + parseInt((p + "00").slice(0, 2), 10));
};

/** Expected price at each eligible mandi for the nearest horizon of the naive forecast: point + that mandi's usual
 * difference, minus one transport cost (CHAT-62 default unless the manager entered one). Rupees for display only. */
export function mandiValues(fc: OutlookSet | null, transport: string, transportByMandi?: Record<string, string>) {
  const out: Record<string, MapValue> = {};
  const naive = fc?.methods.find((m) => m.method === "NAIVE") ?? fc?.methods[0];
  const first = naive?.horizons.slice().sort((a, b) => a.h - b.h)[0];
  if (!fc || !first) return { values: out, horizon: null };
  for (const c of fc.candidate_mandis) {
    if (c.status !== "ELIGIBLE" || c.basis_inr_per_quintal === null) continue;
    const tr = transportByMandi?.[c.mandi_id] ?? transport;
    if (!/^\d+\.\d{2}$/.test(tr)) continue;
    const price = paise(first.point_inr_per_quintal) + paise(c.basis_inr_per_quintal);
    out[c.mandi_id] = { price: price / 100, transport: paise(tr) / 100, net: (price - paise(tr)) / 100 };
  }
  return { values: out, horizon: first };
}
