import * as SecureStore from "expo-secure-store";
import { Platform } from "react-native";

// Phone par tokens SecureStore (Keychain/Keystore) me; web par localStorage me.
const webStorage = (): Storage | undefined =>
  typeof globalThis !== "undefined" && "localStorage" in globalThis ? globalThis.localStorage : undefined;

export async function getItem(key: string): Promise<string | null> {
  if (Platform.OS === "web") return webStorage()?.getItem(key) ?? null;
  return SecureStore.getItemAsync(key);
}

export async function setItem(key: string, value: string): Promise<void> {
  if (Platform.OS === "web") {
    webStorage()?.setItem(key, value);
    return;
  }
  await SecureStore.setItemAsync(key, value);
}

export async function removeItem(key: string): Promise<void> {
  if (Platform.OS === "web") {
    webStorage()?.removeItem(key);
    return;
  }
  await SecureStore.deleteItemAsync(key);
}
