import * as Updates from "expo-updates";
import { useEffect, useRef } from "react";
import { AppState } from "react-native";

// EAS Update: `eas update` se bheja gaya naya version app me apne aap lag jata hai.
// Ye sirf EAS build wale asli app me chalta hai. Expo Go aur development me ye kuch nahi karta.

/** App khulne ke itni der ke andar update download ho jaye toh turant lagao (user ne abhi kuch shuru nahi kiya hota). */
const LAUNCH_WINDOW_MS = 15_000;
/** Itni der background me rehne ke baad wapas aane par naya update dekho. Chhoti gap (jaise focus timer) me app restart nahi hota. */
const AWAY_BEFORE_CHECK_MS = 30 * 60_000;

async function applyLatestUpdate(alreadyDownloaded: boolean): Promise<void> {
  try {
    if (!alreadyDownloaded) {
      const check = await Updates.checkForUpdateAsync();
      if (!check.isAvailable) return;
      await Updates.fetchUpdateAsync();
    }
    await Updates.reloadAsync();
  } catch {
    // Internet na ho ya update server na mile toh chhod do; agli baar app khulne par phir koshish hogi.
  }
}

export function useAutoUpdates(): void {
  const { isUpdatePending } = Updates.useUpdates();
  const launchedAt = useRef(Date.now());
  const pending = useRef(false);
  const backgroundSince = useRef<number | null>(null);

  // App khulte hi expo-updates khud naya update dhundhta aur download karta hai. Jaldi mil gaya toh turant lagao,
  // warna wo agli baar app kholne par apne aap lag jayega.
  useEffect(() => {
    pending.current = isUpdatePending;
    if (isUpdatePending && Date.now() - launchedAt.current < LAUNCH_WINDOW_MS) {
      void applyLatestUpdate(true);
    }
  }, [isUpdatePending]);

  // App der tak background me raha (phone me khula pada raha) aur wapas aaya: tab bhi naya update dekho.
  useEffect(() => {
    if (!Updates.isEnabled) return undefined;
    const subscription = AppState.addEventListener("change", (state) => {
      if (state === "background") {
        backgroundSince.current = Date.now();
        return;
      }
      if (state !== "active" || backgroundSince.current === null) return;
      const away = Date.now() - backgroundSince.current;
      backgroundSince.current = null;
      if (away >= AWAY_BEFORE_CHECK_MS) void applyLatestUpdate(pending.current);
    });
    return () => subscription.remove();
  }, []);
}
