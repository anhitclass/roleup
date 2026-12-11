import type { Lang, StringKey } from "../i18n";

const DAYS: Record<Lang, string[]> = {
  hinglish: ["Ravivaar", "Somvaar", "Mangalvaar", "Budhvaar", "Guruvaar", "Shukravaar", "Shanivaar"],
  hi: ["रविवार", "सोमवार", "मंगलवार", "बुधवार", "गुरुवार", "शुक्रवार", "शनिवार"],
  en: ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"],
};
const SHORT_MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const MONTHS: Record<Lang, string[]> = {
  hinglish: SHORT_MONTHS,
  en: SHORT_MONTHS,
  hi: ["जनवरी", "फ़रवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त", "सितंबर", "अक्टूबर", "नवंबर", "दिसंबर"],
};
const RANGE_JOIN: Record<Lang, string> = { hinglish: "se", hi: "से", en: "to" };

function parseDate(iso: string): Date {
  const [year, month, day] = iso.slice(0, 10).split("-").map(Number);
  return new Date(year, month - 1, day);
}

/** "2026-12-02" -> "Wednesday, 2 Dec" / "बुधवार, 2 दिसंबर" / "Budhvaar, 2 Dec" */
export function diaryDate(iso: string, lang: Lang): string {
  const date = parseDate(iso);
  return `${DAYS[lang][date.getDay()]}, ${date.getDate()} ${MONTHS[lang][date.getMonth()]}`;
}

/** "30 Nov to 6 Dec" */
export function weekRange(startIso: string, endIso: string, lang: Lang): string {
  const start = parseDate(startIso);
  const end = parseDate(endIso);
  const months = MONTHS[lang];
  return `${start.getDate()} ${months[start.getMonth()]} ${RANGE_JOIN[lang]} ${end.getDate()} ${months[end.getMonth()]}`;
}

/** "06:30" ya "18:05:00" -> { clock: "6:30", period: "AM" } */
export function splitClock(value: string): { clock: string; period: "AM" | "PM" } {
  const [hours, minutes] = value.split(":").map(Number);
  const hour12 = hours % 12 === 0 ? 12 : hours % 12;
  return { clock: `${hour12}:${String(minutes).padStart(2, "0")}`, period: hours < 12 ? "AM" : "PM" };
}

export function clock12(value: string): string {
  const { clock, period } = splitClock(value);
  return `${clock} ${period}`;
}

/** Server ke ISO time ("2026-12-02T15:00:00+05:30") se wahi local time dikhata hai jo server ne bheja. */
export function clockFromIso(iso: string): string {
  return clock12(iso.slice(11, 16));
}

export function sleepHours(wake: string, sleep: string): number {
  const toMinutes = (value: string) => {
    const [hours, minutes] = value.split(":").map(Number);
    return hours * 60 + minutes;
  };
  return ((((toMinutes(wake) - toMinutes(sleep)) % 1440) + 1440) % 1440) / 60;
}

/** "5 min pehle" jaisa relative time, app ki bhasha me. */
export function timeAgo(iso: string, t: (key: StringKey, params?: Record<string, string | number>) => string): string {
  const minutes = Math.max(0, Math.round((Date.now() - Date.parse(iso)) / 60000));
  if (minutes < 1) return t("justNow");
  if (minutes < 60) return t("minutesAgo", { n: minutes });
  const hours = Math.round(minutes / 60);
  if (hours < 24) return t("hoursAgo", { n: hours });
  return t("daysAgo", { n: Math.round(hours / 24) });
}
