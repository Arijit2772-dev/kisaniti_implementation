import { Suspense } from "react";
import { notFound } from "next/navigation";
import { PageHead } from "@/components/PageHead";
import type { MapMandi } from "@/components/PunjabMap";
import { PlansPanel, type PlanStateRow, type PlanSummary } from "@/components/PlansPanel";
import { Protected } from "@/components/Protected";
import { hasLocale } from "@/i18n/config";
import { getDictionary } from "@/i18n/dictionaries";
import { serverGet } from "@/lib/session";

export default async function PlansPage({ params }: { params: Promise<{ lang: string }> }) {
  const { lang } = await params;
  if (!hasLocale(lang)) notFound();
  const d = await getDictionary(lang);
  return (
    <Suspense fallback={<p className="muted loading">{d.common.loading}</p>}>
      <Protected lang={lang}>
        {async (p, dict) => {
          const [initial, states, mandis] = await Promise.all([
            serverGet<PlanSummary[]>("/plans"),
            serverGet<PlanStateRow[]>("/plan-states"),
            serverGet<MapMandi[]>("/mandis?limit=500"),
          ]);
          return (
            <>
              <PageHead icon="plan" kicker={dict.shell.plans} title={dict.plans.title} intro={dict.plans.intro} />
              <PlansPanel
                lang={lang}
                mandis={mandis ?? []}
                mapText={dict.map}
                csrf={p.csrf_token}
                canWrite={p.capabilities.includes("data.write")}
                t={dict.plans}
                datasetStatus={dict.prices.status}
                errors={dict.errors}
                initial={initial ?? []}
                states={states ?? []}
              />
            </>
          );
        }}
      </Protected>
    </Suspense>
  );
}
