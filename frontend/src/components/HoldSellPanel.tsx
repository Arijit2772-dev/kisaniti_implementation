"use client";
import { accountLabel } from "@/lib/account-label";
import { useState } from "react";
import { api, problemText } from "@/lib/api-client";
import type { LotRow, MemberRef } from "@/components/LotsPanel";
import { Icon } from "@/components/Icon";
import { DEFAULT_TRANSPORT } from "@/lib/outlook";

type Text = Record<string, string>;
export interface HoldSellText {
  title: string;
  intro: string;
  lot: string;
  transport: string;
  details: string;
  submit: string;
  working: string;
  p0: string;
  storage: string;
  horizon: string;
  paramsUnset: string;
  label: string;
  transportFormat: string;
  parametersRefused: string;
  rec: Text;
  reasons: Text;
  notes: Text;
  storageCat: Text;
  modelStatus: Text;
}
interface Advice {
  recommendation: string;
  reasons: string[];
  notes: string[];
  p0: null | {
    inr_per_quintal: string;
    mandi_name: string;
    target_date: string;
    forecast_point_inr_per_quintal: string;
    basis_inr_per_quintal: string;
    transport_inr_per_quintal: string;
  };
  storage: { category: string };
  horizons: { h: number; model_status: string }[];
}

const MONEY = /^(0|[1-9]\d{0,5})\.\d{2}$/;
const fill = (s: string, v: Record<string, string>) => s.replace(/\{(\w+)\}/g, (_, k: string) => v[k] ?? "");

/** holdsell/v1 (rules 1-3, CHAT-59): information for the manager; it reserves, sells and sends nothing. */
export function HoldSellPanel({ lots, members, t, errors }: { lots: LotRow[]; members: MemberRef[]; t: HoldSellText; errors: Text }) {
  const [picked, setPicked] = useState("");
  const lotId = lots.some((l) => l.id === picked) ? picked : (lots[0]?.id ?? "");
  const [transport, setTransport] = useState(DEFAULT_TRANSPORT);
  const [busy, setBusy] = useState(false);
  const [advice, setAdvice] = useState<Advice | null>(null);
  const [problem, setProblem] = useState("");
  const name = (id: string) => accountLabel(members.find((m) => m.id === id)?.display_name ?? id);

  async function ask(e: React.FormEvent) {
    e.preventDefault();
    setProblem("");
    setAdvice(null);
    if (transport && !MONEY.test(transport)) return setProblem(t.transportFormat);
    setBusy(true);
    const q = transport ? `?transport_inr_per_quintal=${transport}` : "";
    const r = await api<Advice>(`/lots/${lotId}/hold-sell-advice${q}`);
    setBusy(false);
    if (r.ok) setAdvice(r.data);
    else setProblem(r.problem.issueCode === "HOLD_SELL_PARAMETERS_UNSET" ? t.parametersRefused : problemText(errors, r.problem));
  }

  if (!lots.length) return null;
  return (
    <section className="card" aria-labelledby="hold-sell">
      <h2 id="hold-sell">
        <Icon name="scale" /> {t.title}
      </h2>
      <p className="muted">{t.intro}</p>
      <form className="form" onSubmit={ask}>
        <label>
          {t.lot}
          <select value={lotId} onChange={(e) => setPicked(e.target.value)}>
            {lots.map((l) => (
              <option key={l.id} value={l.id}>
                {name(l.member_id)} · {l.source_variety ?? "—"} · {l.balance.available_kg} kg
              </option>
            ))}
          </select>
        </label>
        <label>
          {t.transport}
          <input inputMode="decimal" placeholder="35.00" value={transport} onChange={(e) => setTransport(e.target.value.trim())} />
        </label>
        <button type="submit" disabled={busy || !lotId}>
          {busy ? t.working : t.submit}
        </button>
      </form>
      {problem && (
        <p className="issue" role="alert">
          {problem}
        </p>
      )}
      {advice && (
        <div role="status" aria-live="polite">
          <p className={`answer${advice.recommendation === "SELL_NOW" ? "" : advice.recommendation === "UNAVAILABLE" ? " warn" : ""}`}>
            <Icon name={advice.recommendation === "SELL_NOW" ? "sale" : advice.recommendation === "UNAVAILABLE" ? "info" : "scale"} size={26} />
            <strong data-testid="hold-sell-recommendation">{t.rec[advice.recommendation] ?? advice.recommendation}</strong>
          </p>
          <ul>
            {[...advice.reasons, ...advice.notes].map((c) => (
              <li key={c}>{t.reasons[c] ?? t.notes[c] ?? c}</li>
            ))}
          </ul>
          {advice.p0 && (
            <p>
              {fill(t.p0, {
                price: advice.p0.inr_per_quintal,
                mandi: advice.p0.mandi_name,
                date: advice.p0.target_date,
                point: advice.p0.forecast_point_inr_per_quintal,
                basis: advice.p0.basis_inr_per_quintal,
                transport: advice.p0.transport_inr_per_quintal,
              })}
            </p>
          )}
          <p>{fill(t.storage, { category: t.storageCat[advice.storage.category] ?? advice.storage.category })}</p>
          <details>
            <summary>{t.details}</summary>
            <ul className="muted">
              {advice.horizons.map((h) => (
                <li key={h.h}>{fill(t.horizon, { h: String(h.h), status: t.modelStatus[h.model_status] ?? h.model_status })}</li>
              ))}
            </ul>
            <p className="muted">{t.paramsUnset}</p>
          </details>
          <p className="banner" role="note">
            {t.label}
          </p>
        </div>
      )}
    </section>
  );
}
