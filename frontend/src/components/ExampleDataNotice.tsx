import { getMeta } from "@/lib/health";

export async function ExampleDataNotice({ text }: { text: string }) {
  const meta = await getMeta();
  if (!meta.ok || meta.data.mode === "LIVE") return null;
  return (
    <div className="example-data-notice" role="note">{text}</div>
  );
}
