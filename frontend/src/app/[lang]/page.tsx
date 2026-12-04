import { Suspense } from "react";
import { notFound } from "next/navigation";
import { Protected } from "@/components/Protected";
import { hasLocale } from "@/i18n/config";
import { format, getDictionary } from "@/i18n/dictionaries";
import { getMeta } from "@/lib/health";
import { serverGet } from "@/lib/session";

/** The manager's starting point: the work in the order it is done, each step one link. */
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
          const [meta, members, lots, plans, states] = await Promise.all([
            getMeta(),
            reads ? serverGet<unknown[]>("/members") : null,
            reads ? serverGet<unknown[]>("/lots") : null,
            reads ? serverGet<{ id: string; status: string }[]>("/plans") : null,
            reads ? serverGet<{ plan_id: string; status: string }[]>("/plan-states") : null,
          ]);
          const stateOf = new Map((states ?? []).map((x) => [x.plan_id, x.status]));
          const waiting = (plans ?? []).filter((x) => (stateOf.get(x.id) ?? x.status) === "PROPOSED").length;
          const steps: [string, string, string][] = reads
            ? [
                ["members", dict.shell.members, h.s1],
                ["contacts", dict.shell.contacts, h.s2],
                ["lots", dict.shell.lots, h.s3],
                ["prices", dict.shell.prices, h.s4],
                ["plans", dict.shell.plans, h.s5],
                ["plans", dict.handover.send, h.s6],
                ["sales", dict.shell.sales, h.s7],
              ]
            : [];
          if (p.capabilities.includes("users.manage")) steps.push(["users", dict.shell.users, h.s8]);
          return (
            <>
              <h1>{format(h.welcome, { name: p.display_name })}</h1>
              <p className="muted">
                <strong>{p.fpo_name ?? dict.shell.noFpo}</strong> · {(dict.shell.roles as Record<string, string>)[p.role] ?? p.role}
              </p>
              {meta.ok && meta.data.mode !== "LIVE" && (
                <p className="banner" role="status">
                  {h.demo}
                </p>
              )}
              {reads && (
                <p>
                  {format(h.counts, {
                    members: String(members?.length ?? 0),
                    lots: String(lots?.length ?? 0),
                    plans: String(waiting),
                  })}
                </p>
              )}
              <h2>{h.steps}</h2>
              <ol className="steps">
                {steps.map(([path, label, text], i) => (
                  <li key={i}>
                    <a href={`/${lang}/${path}`}>
                      <strong>{label}</strong>
                    </a>
                    <br />
                    <span className="muted">{text}</span>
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
