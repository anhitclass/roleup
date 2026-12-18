const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const DAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];

/** Indian grouping: 1,23,456 */
export function num(value: number | null | undefined): string {
  if (value === null || value === undefined) return "-";
  return value.toLocaleString("en-IN");
}

function toDate(value: string): Date {
  // "2026-12-14" ko local date maano (UTC shift se ek din peeche na jaye)
  return /^\d{4}-\d{2}-\d{2}$/.test(value) ? new Date(`${value}T00:00:00`) : new Date(value);
}

export function day(value: string | null | undefined): string {
  if (!value) return "-";
  const d = toDate(value);
  return `${d.getDate()} ${MONTHS[d.getMonth()]} ${d.getFullYear()}`;
}

export function shortDay(value: string): string {
  const d = toDate(value);
  return `${d.getDate()} ${MONTHS[d.getMonth()]}`;
}

export function weekday(value: Date): string {
  return `${DAYS[value.getDay()]}, ${value.getDate()} ${MONTHS[value.getMonth()]}`;
}

export function clock(value: string | null | undefined): string {
  if (!value) return "-";
  const [h, m] = value.split(":").map(Number);
  const hour = h % 12 || 12;
  return `${hour}:${String(m).padStart(2, "0")} ${h < 12 ? "AM" : "PM"}`;
}

export function dateTime(value: string | null | undefined): string {
  if (!value) return "-";
  const d = new Date(value);
  const hour = d.getHours() % 12 || 12;
  return `${d.getDate()} ${MONTHS[d.getMonth()]}, ${hour}:${String(d.getMinutes()).padStart(2, "0")} ${d.getHours() < 12 ? "AM" : "PM"}`;
}

export function ago(value: string | null | undefined): string {
  if (!value) return "never";
  const minutes = Math.round((Date.now() - new Date(value).getTime()) / 60000);
  if (minutes < 1) return "just now";
  if (minutes < 60) return `${minutes} min ago`;
  const hours = Math.round(minutes / 60);
  if (hours < 24) return `${hours} ${hours === 1 ? "hour" : "hours"} ago`;
  const days = Math.round(hours / 24);
  if (days < 30) return `${days} ${days === 1 ? "day" : "days"} ago`;
  return day(value);
}

export function plural(count: number, one: string, many: string): string {
  return `${num(count)} ${count === 1 ? one : many}`;
}

/** ISO timestamp ka local time, jaise "6:05 PM". */
export function timeOf(value: string | null | undefined): string {
  if (!value) return "-";
  const d = new Date(value);
  return clock(`${d.getHours()}:${d.getMinutes()}`);
}
