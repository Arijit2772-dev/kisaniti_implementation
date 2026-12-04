"use client";
import { usePathname } from "next/navigation";
import { Icon, type IconName } from "@/components/Icon";

/** The menu: one icon and one word per page; the page you are on is marked. */
export function NavLinks({ lang, items, label }: { lang: string; items: [string, IconName, string][]; label: string }) {
  const path = usePathname() ?? "";
  return (
    <nav className="shell-nav" aria-label={label}>
      {items.map(([to, icon, text]) => {
        const href = `/${lang}${to}`;
        const here = to === "" ? path === href : path === href || path.startsWith(`${href}/`);
        return (
          <a key={to} href={href} aria-current={here ? "page" : undefined}>
            <Icon name={icon} size={18} />
            {text}
          </a>
        );
      })}
    </nav>
  );
}
