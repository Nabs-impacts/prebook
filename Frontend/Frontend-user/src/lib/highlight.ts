export interface HighlightRun {
  text: string;
  highlight: boolean;
}

function escapePattern(value: string): string {
  return value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

export function buildHighlightRuns(
  text: string,
  words: string[],
): HighlightRun[] {
  const patterns = words
    .map((word) => word.trim())
    .filter(Boolean)
    .map(escapePattern);

  if (patterns.length === 0) {
    return [{ text, highlight: true }];
  }

  const matcher = new RegExp(`(${patterns.join("|")})`, "gi");
  const parts = text.split(matcher).filter((part) => part.length > 0);

  if (parts.length <= 1) {
    return [{ text, highlight: true }];
  }

  return parts.map((part) => ({
    text: part,
    highlight: patterns.some(
      (pattern) => part.toLowerCase() === pattern.toLowerCase(),
    ),
  }));
}
