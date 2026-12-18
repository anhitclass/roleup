import { useEffect, useRef, useState, type KeyboardEvent, type ReactNode } from "react";

import { num, shortDay } from "../lib/format";
import type { SeriesPoint } from "../lib/types";

function niceCeil(value: number): number {
  if (value <= 4) return 4;
  const power = 10 ** Math.floor(Math.log10(value));
  for (const step of [1, 2, 2.5, 5, 10]) {
    if (step * power >= value) return step * power;
  }
  return 10 * power;
}

function useWidth<T extends HTMLElement>(): [React.RefObject<T | null>, number] {
  const ref = useRef<T>(null);
  const [width, setWidth] = useState(320);
  useEffect(() => {
    const element = ref.current;
    if (!element) return undefined;
    const observer = new ResizeObserver(([entry]) => setWidth(Math.max(200, Math.round(entry.contentRect.width))));
    observer.observe(element);
    return () => observer.disconnect();
  }, []);
  return [ref, width];
}

/**
 * Ek series ki line (30 din). Crosshair date par chipakta hai, tooltip me pehle value phir date.
 * Keyboard: chart par Tab, phir ← → se din badlo. Neeche "table me dekho" me saari ginti.
 */
export function LineChart({ title, points, unit }: { title: string; points: SeriesPoint[]; unit: string }) {
  const [box, width] = useWidth<HTMLDivElement>();
  const [active, setActive] = useState<number | null>(null);
  const height = 150;
  const pad = { top: 14, right: 44, bottom: 26, left: 36 };
  const plotW = width - pad.left - pad.right;
  const plotH = height - pad.top - pad.bottom;
  const max = niceCeil(Math.max(0, ...points.map((p) => p.value)));
  const step = points.length > 1 ? plotW / (points.length - 1) : 0;
  const x = (i: number) => pad.left + i * step;
  const y = (v: number) => pad.top + plotH - (v / max) * plotH;
  const line = points.map((p, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${y(p.value).toFixed(1)}`).join(" ");
  const area = points.length ? `${line} L${x(points.length - 1)},${pad.top + plotH} L${x(0)},${pad.top + plotH} Z` : "";
  const last = points.length - 1;
  const total = points.reduce((sum, p) => sum + p.value, 0);

  const pick = (clientX: number, rect: DOMRect) => {
    const index = Math.round((clientX - rect.left - pad.left) / (step || 1));
    setActive(Math.max(0, Math.min(last, index)));
  };
  const onKey = (event: KeyboardEvent) => {
    if (event.key === "ArrowLeft") setActive((i) => Math.max(0, (i ?? last) - 1));
    else if (event.key === "ArrowRight") setActive((i) => Math.min(last, (i ?? last) + 1));
    else return;
    event.preventDefault();
  };
  const shown = active ?? null;

  return (
    <figure className="chart">
      <figcaption className="chart-title">
        <span>{title}</span>
        <span className="chart-total">
          {num(total)} {unit} in 30 days
        </span>
      </figcaption>
      <div className="chart-box" ref={box}>
        <svg
          width={width}
          height={height}
          role="img"
          aria-label={`${title}: today ${num(points[last]?.value ?? 0)}, last 30 days ${num(total)}`}
          tabIndex={0}
          onKeyDown={onKey}
          onBlur={() => setActive(null)}
          onPointerMove={(event) => pick(event.clientX, event.currentTarget.getBoundingClientRect())}
          onPointerLeave={() => setActive(null)}
        >
          {[0, max / 2, max].map((tick) => (
            <g key={tick}>
              <line className="grid" x1={pad.left} x2={pad.left + plotW} y1={y(tick)} y2={y(tick)} />
              <text className="axis" x={pad.left - 8} y={y(tick) + 4} textAnchor="end">
                {num(tick)}
              </text>
            </g>
          ))}
          {points.length ? (
            <>
              {[0, Math.floor(last / 2), last].map((i) => (
                <text key={i} className="axis" x={x(i)} y={height - 6} textAnchor={i === 0 ? "start" : i === last ? "end" : "middle"}>
                  {shortDay(points[i].date)}
                </text>
              ))}
              <path className="area" d={area} />
              <path className="line" d={line} />
              <circle className="end-dot" cx={x(last)} cy={y(points[last].value)} r={4} />
              <text className="end-label" x={x(last) + 9} y={y(points[last].value) + 4}>
                {num(points[last].value)}
              </text>
              {shown !== null ? (
                <g>
                  <line className="crosshair" x1={x(shown)} x2={x(shown)} y1={pad.top} y2={pad.top + plotH} />
                  <circle className="end-dot" cx={x(shown)} cy={y(points[shown].value)} r={4} />
                </g>
              ) : null}
            </>
          ) : null}
        </svg>
        {shown !== null && points[shown] ? (
          <div className="chart-tip" style={{ left: Math.min(Math.max(x(shown), 60), width - 60), top: 0 }}>
            <strong>{num(points[shown].value)}</strong>
            <span>{shortDay(points[shown].date)}</span>
          </div>
        ) : null}
      </div>
      <details className="chart-table">
        <summary>Show as table</summary>
        <table>
          <thead>
            <tr>
              <th scope="col">Date</th>
              <th scope="col">{title}</th>
            </tr>
          </thead>
          <tbody>
            {[...points].reverse().map((p) => (
              <tr key={p.date}>
                <td>{shortDay(p.date)}</td>
                <td>{num(p.value)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </figure>
  );
}

/** Bade se chhote ki line-up: ek rang, patli bar, value bar ke sire par. Hover/focus par hissa (%) bhi. */
export function BarList({ rows, unit }: { rows: { key: string; label: ReactNode; value: number }[]; unit: string }) {
  const [hover, setHover] = useState<string | null>(null);
  const max = Math.max(1, ...rows.map((row) => row.value));
  const total = rows.reduce((sum, row) => sum + row.value, 0) || 1;
  return (
    <ul className="bar-list">
      {rows.map((row) => (
        <li
          key={row.key}
          tabIndex={0}
          onPointerEnter={() => setHover(row.key)}
          onPointerLeave={() => setHover(null)}
          onFocus={() => setHover(row.key)}
          onBlur={() => setHover(null)}
          aria-label={`${row.value} ${unit}, ${Math.round((row.value / total) * 100)}%`}
        >
          <span className="bar-label">{row.label}</span>
          <span className="bar-track">
            <span className={`bar-fill${hover === row.key ? " is-hover" : ""}`} style={{ width: `${(row.value / max) * 100}%` }} />
            <span className="bar-value">
              {num(row.value)}
              {hover === row.key ? <span className="bar-share"> ({Math.round((row.value / total) * 100)}%)</span> : null}
            </span>
          </span>
        </li>
      ))}
    </ul>
  );
}
