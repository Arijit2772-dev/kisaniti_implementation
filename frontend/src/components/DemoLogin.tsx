import { connection } from "next/server";
import { DemoFill } from "@/components/DemoFill";

// access/v1 amendment A2 (CHAT-60): the public read-only demo login, read from the website's settings per request
// (never baked in at build time) and shown only when both the username and the password are set.
export async function DemoLogin({ t }: { t: { demoTry: string; demoLogin: string; demoUse: string; username: string; password: string } }) {
  await connection();
  const username = process.env.KN_DEMO_USERNAME?.trim();
  const password = process.env.KN_DEMO_PASSWORD?.trim();
  if (!username || !password) return null;
  return (
    <section className="card warn" aria-labelledby="demo-login">
      <h2 id="demo-login">{t.demoTry}</h2>
      <p>{t.demoLogin}</p>
      <dl>
        <dt>{t.username}</dt>
        <dd>
          <code data-testid="demo-username">{username}</code>
        </dd>
        <dt>{t.password}</dt>
        <dd>
          <code data-testid="demo-password">{password}</code>
        </dd>
      </dl>
      <DemoFill username={username} password={password} label={t.demoUse} />
    </section>
  );
}
