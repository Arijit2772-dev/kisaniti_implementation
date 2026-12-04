import { getMeta } from "@/lib/health";

/** The one demonstration notice, on every page, while the API runs in DEMO mode. */
export async function DemoStrip({ text }: { text: string }) {
  const meta = await getMeta();
  if (!meta.ok || meta.data.mode === "LIVE") return null;
  return (
    <div className="demo-strip" role="note">
      <b>DEMO</b>
      <span>{text}</span>
    </div>
  );
}
