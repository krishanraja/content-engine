// The instants compared at a pack, QA and approval boundary use the same
// zoned ISO format as piece_manifest.py. Never infer the server's local zone.
export function validCheck(value: unknown): value is string {
  if (typeof value !== 'string' || !/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,6})?(?:Z|[+-]\d\d:\d\d)$/.test(value)
    || !Number.isFinite(Date.parse(value))) return false
  // Date.parse silently rolls 31 February and 24:00 into the next day.
  return !value.startsWith('0000') && value.slice(11, 13) < '24' && new Date(value.slice(0, 10)).toISOString().slice(0, 10) === value.slice(0, 10)
}

// JS dates drop sub-millisecond precision. Keep the remaining digits when
// comparing a database timestamp with the approval that the Python sealer reads.
export function atOrAfter(value: unknown, earlier: unknown): boolean {
  if (!validCheck(value) || !validCheck(earlier)) return false
  const delta = Date.parse(value) - Date.parse(earlier)
  const fraction = (stamp: string) => (/\.(\d+)/.exec(stamp)?.[1] ?? '').padEnd(6, '0')
  return delta === 0 ? fraction(value) >= fraction(earlier) : delta > 0
}
