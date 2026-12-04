import { redirect } from "next/navigation";
import type { ReactNode } from "react";
import { Shell } from "@/components/Shell";
import type { Locale } from "@/i18n/config";
import { getDictionary, type Dictionary } from "@/i18n/dictionaries";
import { accountLabel } from "@/lib/account-label";
import { getPrincipal, type Principal } from "@/lib/session";

/** Pages that need a signed-in user. Not signed in: to the sign-in page. A pending password change: to that page. */
export async function Protected({
  lang,
  allowPendingPassword = false,
  children,
}: {
  lang: Locale;
  allowPendingPassword?: boolean;
  children: (p: Principal, d: Dictionary) => ReactNode | Promise<ReactNode>;
}) {
  const p = await getPrincipal();
  if (p === null) redirect(`/${lang}/sign-in`);
  const d = await getDictionary(lang);
  if (p === "unavailable") {
    return (
      <main>
        <h1>{d.errors.sessionUnavailable}</h1>
        <p role="alert">{d.errors.network}</p>
        <form method="get">
          <button className="btn" type="submit">{d.common.retry}</button>
        </form>
      </main>
    );
  }
  if (p.must_change_password && !allowPendingPassword) redirect(`/${lang}/change-password`);
  const displayedPrincipal = {
    ...p,
    display_name: accountLabel(p.display_name),
    fpo_name: p.fpo_name && accountLabel(p.fpo_name),
  };
  return (
    <Shell lang={lang} p={displayedPrincipal} d={d} limited={p.must_change_password}>
      {await children(displayedPrincipal, d)}
    </Shell>
  );
}
