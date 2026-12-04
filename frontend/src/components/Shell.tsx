import Image from "next/image";
import type { ReactNode } from "react";
import { Icon, type IconName } from "@/components/Icon";
import { NavLinks } from "@/components/NavLinks";
import { ShellLanguage } from "@/components/ShellLanguage";
import { SignOutButton } from "@/components/SignOutButton";
import type { Locale } from "@/i18n/config";
import type { Dictionary } from "@/i18n/dictionaries";
import type { Principal } from "@/lib/session";

/** The frame around every signed-in page: who and which FPO, language, navigation, sign out. */
export function Shell({ lang, p, d, limited, children }: { lang: Locale; p: Principal; d: Dictionary; limited: boolean; children: ReactNode }) {
  const roles = d.shell.roles as Record<string, string>;
  const reads = p.capabilities.includes("data.read");
  const items: [string, IconName, string][] = [["", "home", d.shell.home]];
  if (reads)
    items.push(
      ["/members", "farmers", d.shell.members],
      ["/contacts", "phone", d.shell.contacts],
      ["/lots", "sack", d.shell.lots],
      ["/prices", "rupee", d.shell.prices],
      ["/plans", "plan", d.shell.plans],
      ["/sales", "sale", d.shell.sales],
      ["/devices", "sensor", d.shell.devices],
    );
  if (p.capabilities.includes("users.manage")) items.push(["/users", "users", d.shell.users]);
  return (
    <div className="shell">
      <header className="shell-bar">
        <div className="shell-id">
          <a className="brand" href={`/${lang}`}>
            <Image className="brand-mark" src="/brand/emblem.png" alt="" width={44} height={44} />
            {d.app.name}
          </a>
          <span className="who">
            <strong>{p.fpo_name ?? d.shell.noFpo}</strong>
            {p.display_name} · {roles[p.role] ?? p.role}
          </span>
        </div>
        <div className="shell-actions">
          <ShellLanguage lang={lang} csrf={p.csrf_token} label={d.language.switchTo} />
          <SignOutButton lang={lang} csrf={p.csrf_token} label={d.shell.signOut} errors={d.errors} />
        </div>
      </header>
      {!limited && <NavLinks lang={lang} items={items} label={d.shell.menu} />}
      <div className="shell-body">
        {/* side photos: wide screens only, decorative (credits in the line below the page) */}
        <aside className="side-photo side-left" aria-hidden="true">
          <Image src="/brand/farmer-sehri.webp" alt="" fill sizes="16rem" />
        </aside>
        <main>{children}</main>
        <aside className="side-photo side-right" aria-hidden="true">
          <Image src="/brand/mandi-grain.webp" alt="" fill sizes="16rem" />
        </aside>
      </div>
      {!limited && (
        <nav className="shell-more" aria-label={d.shell.more}>
          <Icon name="info" size={16} /> {d.shell.about}:{" "}
          {reads && (
            <>
              <a href={`/${lang}/models`}>{d.shell.models}</a> · <a href={`/${lang}/messages`}>{d.shell.messages}</a> ·{" "}
            </>
          )}
          <a href={`/${lang}/status`}>{d.shell.status}</a>
          <span className="photo-credit">
            {d.shell.photoCredit}{" "}
            <a href="https://commons.wikimedia.org/wiki/File:A_Farmer_at_village_Sehri,Punjab.jpg">Jugraj Singh Sehri</a>,{" "}
            <a href="https://commons.wikimedia.org/wiki/File:An_Indian_Farmer_in_Grain_Markeet.jpg">Geet Arts</a> ·{" "}
            <a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>
          </span>
        </nav>
      )}
    </div>
  );
}
