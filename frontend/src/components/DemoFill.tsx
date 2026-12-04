"use client";
import { Icon } from "@/components/Icon";

/** Fills the sign-in form with the public demo login (the values are already shown on the page). */
export function DemoFill({ username, password, label }: { username: string; password: string; label: string }) {
  return (
    <button
      type="button"
      className="btn secondary"
      onClick={() => window.dispatchEvent(new CustomEvent("kn-demo-fill", { detail: { username, password } }))}
    >
      <Icon name="arrow" size={18} />
      {label}
    </button>
  );
}
