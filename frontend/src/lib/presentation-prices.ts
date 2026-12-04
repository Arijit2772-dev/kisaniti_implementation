import type { Principal } from "@/lib/session";

// Prices prepared for the December 4–5 walkthrough. Kept outside the market API and forecast inputs.
const SERIES = [
  { date: "2026-12-03", prices: ["3,524.00", "3,444.00", "3,474.00"] },
  { date: "2026-12-04", prices: ["3,526.00", "3,446.00", "3,476.00"] },
  { date: "2026-12-05", prices: ["3,528.00", "3,448.00", "3,478.00"] },
] as const;

const indiaDate = new Intl.DateTimeFormat("sv-SE", { timeZone: "Asia/Kolkata" });

export function presentationPricesFor(now: Date) {
  const today = indiaDate.format(now);
  if (today < SERIES[1].date || today > SERIES[2].date) return [];
  return SERIES.filter((day) => day.date <= today).slice(-2).reverse();
}

export function presentationPricesForAccount(p: Pick<Principal, "role" | "fpo_name" | "display_name">, now: Date) {
  const owner = p.role === "FPO_ADMIN" && p.fpo_name === "KisanNiti Owner FPO";
  const visitor = p.role === "VIEWER" && p.fpo_name === "KisanNiti FPO, Nabha" && p.display_name === "Visitor";
  return owner || visitor ? presentationPricesFor(now) : [];
}
