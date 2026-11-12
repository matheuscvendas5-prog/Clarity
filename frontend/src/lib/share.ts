// Content shared from another app (WhatsApp → Share → Clarity) on Android.
// The service worker (public/sw.js) receives the share and parks it in this cache, ON THE DEVICE.
// The app reads it once, right after opening, and deletes it — nothing is sent anywhere until
// the user presses the analyze button.
const SHARE_CACHE = "clarity-share-v1";
const META_KEY = "/__share/meta";
const FILE_KEY = "/__share/file";
const MAX_AGE_MS = 10 * 60 * 1000;
const MAX_TEXT = 20000;

export interface SharedContent {
  kind: "text" | "image" | "audio";
  text: string;
  file: File | null;
}

const AUDIO_EXTENSIONS = [".ogg", ".opus", ".oga", ".mp3", ".m4a", ".wav"];

function fileKind(name: string, type: string): "image" | "audio" | "text" | "other" {
  const lower = name.toLowerCase();
  if (type.startsWith("image/")) return "image";
  if (type.startsWith("audio/") || AUDIO_EXTENSIONS.some((extension) => lower.endsWith(extension))) return "audio";
  if (type.startsWith("text/") || lower.endsWith(".txt")) return "text";
  return "other";
}

// Exported chats can be long; the analysis accepts 20.000 characters, so keep the most recent part.
const clip = (text: string) => (text.length > MAX_TEXT ? text.slice(-MAX_TEXT) : text);

export async function consumeSharedContent(): Promise<SharedContent | null> {
  if (!("caches" in window)) return null;
  try {
    const cache = await caches.open(SHARE_CACHE);
    const metaResponse = await cache.match(META_KEY);
    if (!metaResponse) return null;
    const meta = (await metaResponse.json()) as { text?: string; fileName?: string; fileType?: string; at?: number };
    const fileResponse = await cache.match(FILE_KEY);
    const blob = fileResponse ? await fileResponse.blob() : null;
    await cache.delete(META_KEY);
    await cache.delete(FILE_KEY);
    if (!meta.at || Date.now() - meta.at > MAX_AGE_MS) return null; // stale share: drop it

    const text = (meta.text ?? "").trim();
    if (blob && meta.fileName) {
      const type = meta.fileType || blob.type;
      const kind = fileKind(meta.fileName, type);
      if (kind === "text") return { kind: "text", text: clip(`${text}\n${await blob.text()}`.trim()), file: null };
      if (kind === "image" || kind === "audio") return { kind, text: clip(text), file: new File([blob], meta.fileName, { type }) };
    }
    return text ? { kind: "text", text: clip(text), file: null } : null;
  } catch {
    return null; // sharing is a convenience: never break the app because of it
  }
}
