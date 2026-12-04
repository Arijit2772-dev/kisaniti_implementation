import { Suspense } from "react";
import { notFound } from "next/navigation";
import { Icon, type IconName } from "@/components/Icon";
import { Protected } from "@/components/Protected";
import { hasLocale } from "@/i18n/config";
import { format, getDictionary } from "@/i18n/dictionaries";
import { DEFAULT_TRANSPORT, mandiValues, type OutlookSet } from "@/lib/outlook";
import { presentationPricesForAccount } from "@/lib/presentation-prices";
import { serverGet } from "@/lib/session";

interface LotLite {
  balance: { available_kg: string; reserved_kg: string };
}
interface DeviceLite {
  device_id: string;
  active: boolean;
  last_reading_at: string | null;
}

/** "1234.567" kg → grams, so totals stay exact. */
const grams = (s: string) => {
  const [k, g = "0"] = s.split(".");
  return parseInt(k, 10) * 1000 + parseInt((g + "000").slice(0, 3), 10);
};
const quintals = (g: number) => (g / 100000).toLocaleString("en-IN", { maximumFractionDigits: 1 });
/** Sensors with a reading in the last 15 minutes (the storage assessment's own freshness limit). */
function reportingNow(devices: DeviceLite[]) {
  const now = Date.now();
  return devices.filter((x) => x.last_reading_at && now - Date.parse(x.last_reading_at) < 15 * 60_000);
}
const rupees = (n: number) => `₹${n.toLocaleString("en-IN", { maximumFractionDigits: 0 })}`;

/** The manager's starting point: what needs a decision now, the key numbers, the best mandis, then the work in order. */
export default async function Home({ params }: { params: Promise<{ lang: string }> }) {
  const { lang } = await params;
  if (!hasLocale(lang)) notFound();
  const d = await getDictionary(lang);
  return (
    <Suspense fallback={<p className="muted loading">{d.common.loading}</p>}>
      <Protected lang={lang}>
        {async (p, dict) => {
          const h = dict.home;
          const reads = p.capabilities.includes("data.read");
          const [members, lots, plans, states, summary, devices, fc] = reads
            ? await Promise.all([
                serverGet<unknown[]>("/members"),
                serverGet<LotLite[]>("/lots"),
                serverGet<{ id: string; status: string }[]>("/plans"),
                serverGet<{ plan_id: string; status: string }[]>("/plan-states"),
                serverGet<{ newest_observed_on: string | null; days_since_newest: number | null }>("/prices/summary"),
                serverGet<DeviceLite[]>("/devices"),
                serverGet<OutlookSet>("/forecasts?variety=1121"),
              ])
            : [null, null, null, null, null, null, null];
          const stateOf = new Map((states ?? []).map((x) => [x.plan_id, x.status]));
          const waiting = (plans ?? []).filter((x) => (stateOf.get(x.id) ?? x.status) === "PROPOSED").length;
          const approved = (plans ?? []).filter((x) => stateOf.get(x.id) === "APPROVED").length;
          const freeG = (lots ?? []).reduce((a, l) => a + grams(l.balance.available_kg), 0);
          const resG = (lots ?? []).reduce((a, l) => a + grams(l.balance.reserved_kg), 0);
          const age = summary?.days_since_newest ?? null;
          const presentationDays = presentationPricesForAccount(p, new Date());
          const active = (devices ?? []).filter((x) => x.active);
          const live = reportingNow(active);
          const { values } = mandiValues(fc, DEFAULT_TRANSPORT);
          const names = new Map((fc?.candidate_mandis ?? []).map((c) => [c.mandi_id, c.name]));
          const top = Object.entries(values)
            .sort((a, b) => b[1].net - a[1].net)
            .slice(0, 3);

          // the one thing to do first
          let answer = h.allGood;
          let tone = "good";
          let icon: IconName = "check";
          if (waiting > 0) [answer, tone, icon] = [format(h.waitingAnswer, { n: String(waiting) }), "", "plan"];
          else if (!lots?.length) [answer, tone, icon] = [h.startAnswer, "warn", "info"];
          else if (freeG > 0 && top.length)
            [answer, tone, icon] = [
              format(h.sellAnswer, { q: quintals(freeG), mandi: names.get(top[0][0]) ?? "", net: rupees(top[0][1].net) }),
              "",
              "trend",
            ];

          const steps: [string, IconName, string, string][] = reads
            ? [
                ["members", "farmers", dict.shell.members, h.s1],
                ["contacts", "phone", dict.shell.contacts, h.s2],
                ["lots", "sack", dict.shell.lots, h.s3],
                ["prices", "rupee", dict.shell.prices, h.s4],
                ["plans", "plan", dict.shell.plans, h.s5],
                ["plans", "whatsapp", dict.handover.send, h.s6],
                ["sales", "sale", dict.shell.sales, h.s7],
              ]
            : [];
          if (p.capabilities.includes("users.manage")) steps.push(["users", "users", dict.shell.users, h.s8]);
          return (
            <>
              <div className="page-head home-hero">
                <p className="kicker">
                  <Icon name="home" size={16} /> {p.fpo_name ?? dict.shell.noFpo}
                </p>
                <h1>{format(h.welcome, { name: p.display_name })}</h1>
              </div>
              {reads && (
                <>
                  <p className={`answer ${tone}`} data-testid="home-answer">
                    <Icon name={icon} size={24} />
                    <span>{answer}</span>
                  </p>
                  <div className="tiles">
                    <a className={`tile${waiting > 0 ? " alert" : ""}`} href={`/${lang}/plans`}>
                      <span className="label">
                        <Icon name="plan" size={16} /> {h.tWaiting}
                      </span>
                      <span className="value">{waiting}</span>
                      <span className="sub">{format(h.tApproved, { n: String(approved) })}</span>
                    </a>
                    <a className="tile" href={`/${lang}/lots`}>
                      <span className="label">
                        <Icon name="sack" size={16} /> {h.tStock}
                      </span>
                      <span className="value">
                        {quintals(freeG)} <small>{h.quintal}</small>
                      </span>
                      <span className="sub">{format(h.tReserved, { q: quintals(resG) })}</span>
                    </a>
                    <a className="tile" href={`/${lang}/members`}>
                      <span className="label">
                        <Icon name="farmers" size={16} /> {h.tFarmers}
                      </span>
                      <span className="value">{members?.length ?? 0}</span>
                      <span className="sub">{format(h.tLots, { n: String(lots?.length ?? 0) })}</span>
                    </a>
                    <a className="tile" href={`/${lang}/prices`}>
                      <span className="label">
                        <Icon name="clock" size={16} /> {h.tPrices}
                      </span>
                      <span className="value">{summary?.newest_observed_on ?? "—"}</span>
                      <span className="sub">
                        {age === null ? (
                          h.noPrices
                        ) : age > 7 ? (
                          <span className="chip warn">! {format(h.daysOld, { n: String(age) })}</span>
                        ) : (
                          format(h.daysOld, { n: String(age) })
                        )}
                      </span>
                    </a>
                    {presentationDays.length > 0 && (
                      <a className="tile" href={`/${lang}/prices#presentation-price-title`}>
                        <span className="label"><Icon name="rupee" size={16} /> {dict.prices.presentationTitle}</span>
                        <span className="value">{presentationDays[0].date}</span>
                        <span className="sub">{presentationDays.map(({ date }) => date).reverse().join(" – ")}</span>
                      </a>
                    )}
                    <a className="tile" href={`/${lang}/devices`}>
                      <span className="label">
                        <Icon name="sensor" size={16} /> {h.tSensors}
                      </span>
                      <span className="value">
                        {live.length} <small>/ {active.length}</small>
                      </span>
                      <span className="sub">{h.tSensorsSub}</span>
                    </a>
                  </div>
                  {top.length > 0 && (
                    <>
                      <h2>{h.bestMandis}</h2>
                      <p className="muted">{format(h.bestMandisNote, { transport: DEFAULT_TRANSPORT, date: fc?.origin_date ?? "" })}</p>
                      <div className="tiles">
                        {top.map(([id, v], i) => (
                          <a key={id} className={`tile${i === 0 ? " alert" : ""}`} href={`/${lang}/prices`}>
                            <span className="label">
                              <Icon name="pin" size={16} /> {i + 1}. {names.get(id)}
                            </span>
                            <span className="value">{rupees(v.net)}</span>
                            <span className="sub">
                              {rupees(v.price)} − {rupees(v.transport)}
                            </span>
                          </a>
                        ))}
                      </div>
                    </>
                  )}
                </>
              )}
              <h2>{h.steps}</h2>
              <ol className="steps">
                {steps.map(([path, icon2, label, text], i) => (
                  <li key={i}>
                    <a href={`/${lang}/${path}`}>
                      <strong>
                        <Icon name={icon2} /> {label}
                      </strong>
                      <span>{text}</span>
                    </a>
                  </li>
                ))}
              </ol>
            </>
          );
        }}
      </Protected>
    </Suspense>
  );
}
