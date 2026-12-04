import Image from "next/image";
import { Suspense } from "react";
import { notFound, redirect } from "next/navigation";
import { connection } from "next/server";
import { LanguageSwitch } from "@/components/LanguageSwitch";
import { SignInForm } from "@/components/SignInForm";
import { hasLocale, type Locale } from "@/i18n/config";
import { getDictionary } from "@/i18n/dictionaries";
import { getPrincipal } from "@/lib/session";

async function AlreadySignedIn({ lang }: { lang: Locale }) {
  const p = await getPrincipal();
  if (p && p !== "unavailable") redirect(p.must_change_password ? `/${lang}/change-password` : `/${lang}`);
  return null;
}

async function SignInOptions({ lang }: { lang: Locale }) {
  const d = await getDictionary(lang);
  // The shared account is enabled through deployment settings.
  await connection();
  const username = process.env.KN_DEMO_USERNAME?.trim();
  const password = process.env.KN_DEMO_PASSWORD?.trim();
  return <SignInForm t={d.signIn} errors={d.errors} visitor={username && password ? { username, password } : null} />;
}

export default async function SignInPage({ params }: { params: Promise<{ lang: string }> }) {
  const { lang } = await params;
  if (!hasLocale(lang)) notFound();
  const d = await getDictionary(lang);
  return (
    <div className="signin">
      <Suspense fallback={null}>
        <AlreadySignedIn lang={lang} />
      </Suspense>
      <section className="signin-hero">
        <span className="brand">
          <Image className="brand-mark" src="/brand/emblem.png" alt="" width={44} height={44} />
          {d.app.name}
        </span>
        <div>
          <p className="tagline">{d.app.taglineShort}</p>
          {lang !== "pa" && (
            <p className="tagline-pa" lang="pa">
              ਕਿਸਾਨਾਂ ਲਈ ਨਿਰਪੱਖ ਵਿਕਰੀ ਯੋਜਨਾਵਾਂ
            </p>
          )}
        </div>
        <small className="photo-credit">
          <a href="https://commons.wikimedia.org/wiki/File:Paddy_fields_in_Batala,_Gurdaspur,_Punjab.jpg">
            {d.signIn.photoCredit}
          </a>{" · "}
          <a href="https://creativecommons.org/licenses/by-sa/3.0/">CC BY-SA 3.0</a>
        </small>
      </section>
      <main className="signin-form">
        <LanguageSwitch lang={lang} label={d.lang.label} path="/sign-in" />
        <h1>{d.app.name}</h1>
        <p className="muted">{d.app.tagline}</p>
        <h2>{d.signIn.title}</h2>
        <p className="muted">{d.signIn.intro}</p>
        <Suspense fallback={null}>
          <SignInOptions lang={lang} />
        </Suspense>
      </main>
    </div>
  );
}
