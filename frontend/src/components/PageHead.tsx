import { Icon, type IconName } from "@/components/Icon";

/** The same head on every page: icon and section word, the title, one plain sentence of what the page is for. */
export function PageHead({ icon, kicker, title, intro }: { icon: IconName; kicker: string; title: string; intro?: string }) {
  return (
    <div className="page-head">
      <p className="kicker">
        <Icon name={icon} size={16} /> {kicker}
      </p>
      <h1>{title}</h1>
      {intro && <p className="muted">{intro}</p>}
    </div>
  );
}
