/**
 * Kuch packages ko phone ke andar wala (native) hissa chahiye. Expo Go me wo hamesha nahi hota,
 * aur file ke upar import karte hi app crash ho jata hai. Isliye aise packages ko zaroorat par hi
 * load karo: na mile toh null, aur app chalta rahe.
 */
export function loadOptional<T>(load: () => T): T | null {
  try {
    return load();
  } catch {
    return null;
  }
}
