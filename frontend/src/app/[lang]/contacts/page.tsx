import { Suspense } from "react";
import { notFound } from "next/navigation";
import { PageHead } from "@/components/PageHead";
import { ContactsPanel, type ContactRow } from "@/components/ContactsPanel";
import { Protected } from "@/components/Protected";
import { hasLocale } from "@/i18n/config";
import { getDictionary } from "@/i18n/dictionaries";
import { serverGet } from "@/lib/session";

export default async function ContactsPage({ params }: { params: Promise<{ lang: string }> }) {
  const { lang } = await params;
  if (!hasLocale(lang)) notFound();
  const d = await getDictionary(lang);
  return (
    <Suspense fallback={<p className="muted loading">{d.common.loading}</p>}>
      <Protected lang={lang}>
        {async (p, dict) => {
          const rows = (await serverGet<ContactRow[]>("/contacts")) ?? [];
          return (
            <>
              <PageHead icon="phone" kicker={dict.shell.contacts} title={dict.contacts.title} intro={dict.contacts.intro} />
              <ContactsPanel
                csrf={p.csrf_token}
                canWrite={p.capabilities.includes("data.write")}
                t={dict.contacts}
                langs={dict.members.langs}
                errors={dict.errors}
                initial={rows}
              />
            </>
          );
        }}
      </Protected>
    </Suspense>
  );
}
