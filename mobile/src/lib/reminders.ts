import * as Notifications from "expo-notifications";
import { Platform } from "react-native";

import { getItem, setItem } from "./storage";

const KEY = "roleup.reminders";
const CHANNEL = "reminders";

Notifications.setNotificationHandler({
  handleNotification: async () => ({
    shouldShowBanner: true,
    shouldShowList: true,
    shouldPlaySound: false,
    shouldSetBadge: false,
  }),
});

export type ReminderTexts = { morningTitle: string; morningBody: string; eveningTitle: string; eveningBody: string };

export async function remindersOn(): Promise<boolean> {
  return (await getItem(KEY)) === "on";
}

/** Phone par hi chalne wale (local) reminders: uthne ke 10 minute baad, aur shaam 8:30 baje. */
export async function enableReminders(texts: ReminderTexts, wakeTime: string): Promise<boolean> {
  const permission = await Notifications.requestPermissionsAsync();
  if (!permission.granted) return false;
  if (Platform.OS === "android") {
    await Notifications.setNotificationChannelAsync(CHANNEL, {
      name: "Reminders",
      importance: Notifications.AndroidImportance.DEFAULT,
    });
  }
  const [hour, minute] = wakeTime.split(":").map(Number);
  const total = (hour * 60 + minute + 10) % (24 * 60);
  await Notifications.cancelAllScheduledNotificationsAsync();
  await Notifications.scheduleNotificationAsync({
    content: { title: texts.morningTitle, body: texts.morningBody },
    trigger: { type: Notifications.SchedulableTriggerInputTypes.DAILY, hour: Math.floor(total / 60), minute: total % 60, channelId: CHANNEL },
  });
  await Notifications.scheduleNotificationAsync({
    content: { title: texts.eveningTitle, body: texts.eveningBody },
    trigger: { type: Notifications.SchedulableTriggerInputTypes.DAILY, hour: 20, minute: 30, channelId: CHANNEL },
  });
  await setItem(KEY, "on");
  return true;
}

export async function disableReminders(): Promise<void> {
  await Notifications.cancelAllScheduledNotificationsAsync();
  await setItem(KEY, "off");
}
