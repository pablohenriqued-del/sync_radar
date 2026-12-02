/**
 * Resolve URLs devolvidas pelo backend que começam com `/api/...`.
 * No mobile (Expo Go) o celular precisa da URL absoluta do backend; só o browser
 * em modo preview aceita caminhos relativos.
 */
const BACKEND = (process.env.EXPO_PUBLIC_BACKEND_URL ?? "").replace(/\/$/, "");

export function resolveMediaUrl(url?: string | null): string | undefined {
  if (!url) return undefined;
  if (url.startsWith("http://") || url.startsWith("https://")) return url;
  if (url.startsWith("/")) return `${BACKEND}${url}`;
  return url;
}
