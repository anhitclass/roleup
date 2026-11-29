import * as Sharing from "expo-sharing";
import type { ComponentRef, RefObject } from "react";
import type { View } from "react-native";
import { captureRef } from "react-native-view-shot";

/** Card ki photo banakar share sheet kholo (WhatsApp, Instagram story, waghera). */
export async function shareViewAsImage(ref: RefObject<ComponentRef<typeof View> | null>, dialogTitle: string): Promise<void> {
  if (!ref.current) throw new Error("card not ready");
  const uri = await captureRef(ref, { format: "png", quality: 1, result: "tmpfile" });
  if (!(await Sharing.isAvailableAsync())) throw new Error("sharing unavailable");
  await Sharing.shareAsync(uri, { mimeType: "image/png", dialogTitle, UTI: "public.png" });
}
