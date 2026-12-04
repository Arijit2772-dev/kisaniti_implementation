"use client";
import { useMemo, useState } from "react";
import { Icon } from "@/components/Icon";

export interface MapMandi {
  id: string;
  name: string;
  latitude: number | null;
  longitude: number | null;
}
export interface MapValue {
  /** expected price at this mandi, ₹ per quintal (forecast point + this mandi's usual difference) */
  price: number;
  transport: number;
  net: number;
}
export interface MapText {
  title: string;
  caption: string;
  best: string;
  price: string;
  transport: string;
  net: string;
  noValue: string;
  tap: string;
  located: string;
  low: string;
  high: string;
}

/* Simplified outline of Punjab (India), longitude/latitude pairs drawn by hand from the state's extent
   (29.5–32.5 N, 73.9–76.9 E). It is a schematic, not a survey boundary; the dots are the mandis' recorded coordinates. */
const OUTLINE: [number, number][] = [
  [75.85, 32.51], [75.95, 32.27], [75.93, 32.08], [76.15, 31.95], [76.2, 31.72], [76.37, 31.42], [76.55, 31.25],
  [76.65, 31.05], [76.85, 30.86], [76.93, 30.7], [76.85, 30.45], [76.5, 30.17], [76.2, 29.95], [75.95, 29.8],
  [75.6, 29.85], [75.35, 29.75], [74.95, 29.56], [74.6, 29.55], [74.3, 29.9], [73.9, 30.1], [73.88, 30.4],
  [74.35, 30.85], [74.55, 31.15], [74.55, 31.45], [74.85, 31.75], [75.0, 32.05], [75.35, 32.35], [75.55, 32.45],
];
const TOWNS: [string, number, number][] = [
  ["Amritsar", 74.87, 31.63], ["Jalandhar", 75.58, 31.33], ["Ludhiana", 75.86, 30.9], ["Patiala", 76.39, 30.34],
  ["Bathinda", 74.95, 30.21], ["Chandigarh", 76.78, 30.73],
];
const W = 360;
const H = 380;
const LON0 = 73.75;
const LON1 = 77.05;
const LAT0 = 29.4;
const LAT1 = 32.65;
// equirectangular with cos(31°) for longitude, fitted into W × H
const KX = Math.cos((31 * Math.PI) / 180);
const SCALE = Math.min(W / ((LON1 - LON0) * KX), H / (LAT1 - LAT0));
const x = (lon: number) => (lon - LON0) * KX * SCALE;
const y = (lat: number) => (LAT1 - lat) * SCALE;
const OUTLINE_PATH = OUTLINE.map(([lo, la], i) => `${i ? "L" : "M"}${x(lo).toFixed(1)},${y(la).toFixed(1)}`).join("") + "Z";

// light to dark red: higher net = darker (and the best one also gets a ring and a word)
function shade(t: number) {
  const a = [255, 196, 184];
  const b = [174, 24, 0];
  const c = a.map((v, i) => Math.round(v + (b[i] - v) * t));
  return `rgb(${c[0]},${c[1]},${c[2]})`;
}
const rupees = (n: number) => `₹${n.toLocaleString("en-IN", { maximumFractionDigits: 0 })}`;

export function PunjabMap({ mandis, values, t }: { mandis: MapMandi[]; values: Record<string, MapValue>; t: MapText }) {
  const placed = useMemo(() => mandis.filter((m) => m.latitude !== null && m.longitude !== null), [mandis]);
  // every mandi with a value is ranked (also those without a recorded location); only located ones get a dot
  const ranked = useMemo(
    () => mandis.filter((m) => values[m.id]).sort((a, b) => values[b.id].net - values[a.id].net),
    [mandis, values],
  );
  const onMap = (m: MapMandi) => m.latitude !== null && m.longitude !== null;
  const best = ranked[0];
  const [picked, setPicked] = useState<string | null>(null);
  const shown = mandis.find((m) => m.id === (picked ?? best?.id)) ?? null;
  const nets = ranked.map((m) => values[m.id].net);
  const lo = Math.min(...nets);
  const hi = Math.max(...nets);
  const v = shown ? values[shown.id] : undefined;
  return (
    <section className="map-layout" aria-label={t.title}>
      <div className="map-wrap">
        <svg viewBox={`-10 -10 ${W + 20} ${H + 20}`} role="img" aria-label={t.title}>
          <path className="map-land" d={OUTLINE_PATH} />
          {TOWNS.map(([n, lo2, la]) => (
            <text key={n} className="map-town" x={x(lo2) + 5} y={y(la) - 4}>
              {n}
            </text>
          ))}
          {placed
            .filter((m) => !values[m.id])
            .map((m) => (
              <circle key={m.id} cx={x(m.longitude!)} cy={y(m.latitude!)} r={2.5} fill="#bab6b6">
                <title>{`${m.name}: ${t.noValue}`}</title>
              </circle>
            ))}
          {ranked
            .filter(onMap)
            .reverse()
            .map((m) => {
              const val = values[m.id];
              const k = hi > lo ? (val.net - lo) / (hi - lo) : 1;
              return (
                <circle
                  key={m.id}
                  className={`map-dot${shown?.id === m.id ? " picked" : ""}`}
                  cx={x(m.longitude!)}
                  cy={y(m.latitude!)}
                  r={m.id === best?.id ? 9 : 6.5}
                  fill={shade(k)}
                  tabIndex={0}
                  role="button"
                  aria-label={`${m.name}: ${t.net} ${rupees(val.net)}`}
                  onClick={() => setPicked(m.id)}
                  onKeyDown={(e) => (e.key === "Enter" || e.key === " ") && setPicked(m.id)}
                >
                  <title>{`${m.name}: ${rupees(val.net)}`}</title>
                </circle>
              );
            })}
          {best && onMap(best) && (
            <text className="map-label" x={x(best.longitude!) + 11} y={y(best.latitude!) + 4}>
              ★ {best.name}
            </text>
          )}
        </svg>
        <div className="map-scale">
          <span>{t.low}</span>
          <span className="bar" />
          <span>{t.high}</span>
        </div>
        <p className="muted">
          {t.caption} {t.located.replace("{n}", String(placed.length)).replace("{m}", String(mandis.length))}
        </p>
      </div>
      <div className="card" style={{ marginTop: 0 }} aria-live="polite">
        {shown && v ? (
          <>
            <p className="kicker">
              <Icon name="pin" size={16} /> {shown.id === best?.id ? t.best : t.tap}
            </p>
            <h3>{shown.name}</h3>
            <div className="tiles" style={{ marginBottom: 0 }}>
              <div className="tile">
                <span className="label">{t.price}</span>
                <span className="value">{rupees(v.price)}</span>
              </div>
              <div className="tile">
                <span className="label">
                  <Icon name="truck" size={16} /> {t.transport}
                </span>
                <span className="value">− {rupees(v.transport)}</span>
              </div>
              <div className={`tile${shown.id === best?.id ? " alert" : ""}`}>
                <span className="label">{t.net}</span>
                <span className="value">{rupees(v.net)}</span>
              </div>
            </div>
          </>
        ) : (
          <p className="muted">{t.noValue}</p>
        )}
        {ranked.length > 1 && (
          <ol className="plain" style={{ marginTop: "1rem" }}>
            {ranked.slice(0, 5).map((m, i) => (
              <li key={m.id}>
                <button type="button" className="link" onClick={() => setPicked(m.id)}>
                  {i + 1}. {m.name} · {rupees(values[m.id].net)}
                </button>
              </li>
            ))}
          </ol>
        )}
      </div>
    </section>
  );
}
