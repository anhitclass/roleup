import Constants from "expo-constants";
import * as Notifications from "expo-notifications";
import { Platform } from "react-native";

import { translate } from "../i18n";
import { api } from "./api";
import { getItem, removeItem, setItem } from "./storage";

/**
 * Server se aane wale push notifications (Expo push service).
 * - App khulte hi phone ka Expo push token backend ko jata hai (/api/notifications/devices/).
 * - Android par har type ke liye alag channel, taaki user phone settings se bhi control kar sake.
 * - Expo Go (Android) me remote push nahi chalta: wahan status "unavailable" aata hai aur app
 *   purane local reminders (lib/reminders.ts) par chalta rehta hai.
 */

const TOKEN_KEY = "roleup.pushToken";

export type PushStatus = "unknown" | "registered" | "denied" | "unavailable";

/** Jo chat abhi screen par khuli hai, uske naye message ka banner nahi dikhate (message wahi dikh raha hai). */
let activeConversationId: number | null = null;

export function setActiveConversation(id: number | null): void {
  activeConversationId = id;
}

Notifications.setNotificationHandler({
  handleNotification: async (notification) => {
    const data = (notification.request.content.data ?? {}) as Record<string, unknown>;
    const sameChat = data.conversation_id != null && Number(data.conversation_id) === activeConversationId;
    return {
      shouldShowBanner: !sameChat,
      shouldShowList: !sameChat,
      shouldPlaySound: false,
      shouldSetBadge: false,
    };
  },
});

// Ye IDs backend ke notifications/categories.py ke "channel" se milni chahiye.
const CHANNELS: { id: string; name: () => string; importance: Notifications.AndroidImportance }[] = [
  { id: "reminders", name: () => translate("chReminders"), importance: Notifications.AndroidImportance.HIGH },
  { id: "competition", name: () => translate("chCompetition"), importance: Notifications.AndroidImportance.DEFAULT },
  { id: "chat", name: () => translate("chChat"), importance: Notifications.AndroidImportance.HIGH },
  { id: "social", name: () => translate("chSocial"), importance: Notifications.AndroidImportance.DEFAULT },
  { id: "announcements", name: () => translate("chAnnouncements"), importance: Notifications.AndroidImportance.DEFAULT },
];

export async function ensureChannels(): Promise<void> {
  if (Platform.OS !== "android") return;
  await Promise.all(
    CHANNELS.map((channel) =>
      Notifications.setNotificationChannelAsync(channel.id, {
        name: channel.name(),
        importance: channel.importance,
        vibrationPattern: [0, 200, 120, 200],
        lightColor: "#1D2B64",
      }),
    ),
  );
}

function projectId(): string | undefined {
  const fromConfig = Constants.expoConfig?.extra?.eas?.projectId;
  const fromEas = (Constants as { easConfig?: { projectId?: string } }).easConfig?.projectId;
  return typeof fromConfig === "string" ? fromConfig : fromEas;
}

/**
 * Permission maangta hai (sirf pehli baar), token banata hai aur backend par register karta hai.
 * `ask = false` par permission dialog nahi dikhata, sirf pehle se mili permission par chalta hai.
 */
export async function registerForPush(ask = true): Promise<PushStatus> {
  if (Platform.OS === "web") return "unavailable";
  try {
    await ensureChannels();
    let permission = await Notifications.getPermissionsAsync();
    if (!permission.granted && permission.canAskAgain && ask) {
      permission = await Notifications.requestPermissionsAsync();
    }
    if (!permission.granted) return "denied";
    const id = projectId();
    const { data: token } = await Notifications.getExpoPushTokenAsync(id ? { projectId: id } : undefined);
    await api.registerDevice({ token, platform: Platform.OS, app_version: Constants.expoConfig?.version ?? "" });
    await setItem(TOKEN_KEY, token);
    return "registered";
  } catch {
    // Expo Go (Android), emulator bina Google Play, ya FCM setup nahi hua
    return "unavailable";
  }
}

/** Logout par: is phone par is account ke push band. Auth token hatane se PEHLE chalao. */
export async function unregisterPush(): Promise<void> {
  const token = await getItem(TOKEN_KEY).catch(() => null);
  if (!token) return;
  try {
    await api.unregisterDevice(token);
  } catch {
    // Server tak na pahunche toh bhi local token hata do; server agli baar khud saaf kar dega
  }
  await removeItem(TOKEN_KEY).catch(() => undefined);
}

export async function forgetPushToken(): Promise<void> {
  await removeItem(TOKEN_KEY).catch(() => undefined);
}

/** Notification ke data se app ka screen: sirf app ke andar wale raaste ("/..."). */
export function urlFromData(data: unknown): string | null {
  const url = data && typeof data === "object" ? (data as Record<string, unknown>).url : null;
  return typeof url === "string" && url.startsWith("/") && !url.startsWith("//") ? url : null;
}
