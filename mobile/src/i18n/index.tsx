import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";

import { getItem, removeItem, setItem } from "../lib/storage";
import { STRINGS, type Lang, type StringKey } from "./strings";

export type { Lang, StringKey } from "./strings";

const STORAGE_KEY = "roleup.language";
let current: Lang = "hinglish";

type Params = Record<string, string | number>;

export function isLang(value: unknown): value is Lang {
  return value === "en" || value === "hi" || value === "hinglish";
}

/** React ke bahar (jaise API client) ke liye abhi ki bhasha. */
export function currentLang(): Lang {
  return current;
}

function format(template: string, params?: Params): string {
  if (!params) return template;
  return template.replace(/\{(\w+)\}/g, (match, name: string) => (name in params ? String(params[name]) : match));
}

export function translate(key: StringKey, params?: Params, lang: Lang = current): string {
  return format(STRINGS[lang][key] ?? STRINGS.en[key], params);
}

type I18nValue = {
  ready: boolean;
  lang: Lang | null;
  setLang: (lang: Lang | null) => Promise<void>;
  t: (key: StringKey, params?: Params) => string;
};

const I18nContext = createContext<I18nValue | null>(null);

export function I18nProvider({ children }: { children: ReactNode }) {
  const [ready, setReady] = useState(false);
  const [lang, setLangState] = useState<Lang | null>(null);

  useEffect(() => {
    let cancelled = false;
    getItem(STORAGE_KEY)
      .then((stored) => {
        if (!cancelled && isLang(stored)) {
          current = stored;
          setLangState(stored);
        }
      })
      .catch(() => undefined)
      .finally(() => {
        if (!cancelled) setReady(true);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const setLang = useCallback(async (next: Lang | null) => {
    if (next) {
      current = next;
      await setItem(STORAGE_KEY, next).catch(() => undefined);
    } else {
      await removeItem(STORAGE_KEY).catch(() => undefined);
    }
    setLangState(next);
  }, []);

  const t = useCallback((key: StringKey, params?: Params) => translate(key, params, lang ?? current), [lang]);
  const value = useMemo(() => ({ ready, lang, setLang, t }), [ready, lang, setLang, t]);
  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
}

export function useI18n(): I18nValue {
  const value = useContext(I18nContext);
  if (!value) throw new Error("useI18n ko I18nProvider ke andar use karo");
  return value;
}
