/** "5 minutes ago", "2 days ago", ... from a date string the backend returns. */
export function timeAgo(dateString?: string | null): string {
  if (!dateString) return "";
  const date = new Date(dateString);
  if (Number.isNaN(date.getTime())) return "";
  const seconds = Math.max(0, Math.floor((Date.now() - date.getTime()) / 1000));
  const units: [string, number][] = [
    ["year", 31536000],
    ["month", 2592000],
    ["week", 604800],
    ["day", 86400],
    ["hour", 3600],
    ["minute", 60],
  ];
  for (const [name, size] of units) {
    const n = Math.floor(seconds / size);
    if (n >= 1) return `${n} ${name}${n > 1 ? "s" : ""} ago`;
  }
  return "just now";
}

/** Month and year an account was created, read from the MongoDB ObjectId's timestamp. */
export function joinedFromId(objectId?: string): string {
  if (!objectId || objectId.length < 8) return "";
  const seconds = parseInt(objectId.slice(0, 8), 16);
  if (Number.isNaN(seconds)) return "";
  return new Date(seconds * 1000).toLocaleDateString(undefined, { month: "long", year: "numeric" });
}

/** Show a 0–5 rating, or "New" when nobody has rated the user yet. */
export function formatRating(rating?: number): string {
  return rating ? rating.toFixed(1) : "New";
}
