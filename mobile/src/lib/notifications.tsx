import * as Notifications from "expo-notifications";
import { router } from "expo-router";
import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { AppState, Platform } from "react-native";

import { api } from "./api";
import { registerForPush, urlFromData, type PushStatus } from "./push";
import { disableReminders, remindersOn } from "./reminders";

type NotificationsValue = {
  /** Inbox me kitne naye (bina padhe) notifications */
  unread: number;
  setUnread: (count: number) => void;
  refreshUnread: () => void;
  /** Is phone par server push ka haal */
  pushStatus: PushStatus;
  retryPush: () => Promise<PushStatus>;
};

const NotificationsContext = createContext<NotificationsValue | null>(null);

/** Login + onboarding ke baad: push register, unread count, aur notification tap karne par sahi screen. */
export function NotificationsProvider({ enabled, children }: { enabled: boolean; children: ReactNode }) {
  const [unread, setUnread] = useState(0);
  const [pushStatus, setPushStatus] = useState<PushStatus>("unknown");
  const handled = useRef<string | null>(null);
  const lastResponse = Notifications.useLastNotificationResponse();

  const refreshUnread = useCallback(() => {
    if (!enabled) return;
    api
      .unreadCount()
      .then((result) => setUnread(result.unread))
      .catch(() => undefined);
  }, [enabled]);

  const retryPush = useCallback(async () => {
    const status = await registerForPush(true);
    setPushStatus(status);
    return status;
  }, []);

  useEffect(() => {
    if (!enabled) {
      setUnread(0);
      setPushStatus("unknown");
      return undefined;
    }
    let cancelled = false;
    (async () => {
      const status = await registerForPush(true);
      if (cancelled) return;
      setPushStatus(status);
      // Server push chal gaya toh phone ke purane local reminders band: warna ek hi baat do baar aati
      if (status === "registered" && (await remindersOn().catch(() => false))) {
        await disableReminders().catch(() => undefined);
      }
    })();
    refreshUnread();
    return () => {
      cancelled = true;
    };
  }, [enabled, refreshUnread]);

  useEffect(() => {
    if (!enabled) return undefined;
    const received = Notifications.addNotificationReceivedListener(() => refreshUnread());
    const appState = AppState.addEventListener("change", (state) => {
      if (state === "active") refreshUnread();
    });
    return () => {
      received.remove();
      appState.remove();
    };
  }, [enabled, refreshUnread]);

  // Notification par tap: padha hua mark karo aur uska screen kholo
  useEffect(() => {
    if (!enabled || !lastResponse) return;
    if (lastResponse.actionIdentifier !== Notifications.DEFAULT_ACTION_IDENTIFIER) return;
    const identifier = lastResponse.notification.request.identifier;
    if (handled.current === identifier) return;
    handled.current = identifier;
    const data = lastResponse.notification.request.content.data as Record<string, unknown> | undefined;
    const notificationId = Number(data?.notification_id);
    if (notificationId) {
      api
        .markRead([notificationId])
        .then((result) => setUnread(result.unread))
        .catch(() => undefined);
    }
    const url = urlFromData(data);
    if (url) setTimeout(() => router.push(url as never), 0);
    void Notifications.clearLastNotificationResponseAsync().catch(() => undefined);
  }, [enabled, lastResponse]);

  // App icon par bina padhe notifications ki ginti (jahan launcher support kare)
  useEffect(() => {
    if (Platform.OS === "web") return;
    void Notifications.setBadgeCountAsync(enabled ? unread : 0).catch(() => undefined);
  }, [enabled, unread]);

  const value = useMemo<NotificationsValue>(
    () => ({ unread, setUnread, refreshUnread, pushStatus, retryPush }),
    [unread, refreshUnread, pushStatus, retryPush],
  );
  return <NotificationsContext.Provider value={value}>{children}</NotificationsContext.Provider>;
}

export function useNotifications(): NotificationsValue {
  const value = useContext(NotificationsContext);
  if (!value) throw new Error("useNotifications ko NotificationsProvider ke andar use karo");
  return value;
}
