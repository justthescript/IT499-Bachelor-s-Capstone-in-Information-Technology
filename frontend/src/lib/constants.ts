/**
 * Application type constants matching Pawlytics API.
 */
export const APPLICATION_TYPES = {
  FOSTER: 'FOSTER',
  ADOPTION: 'ADOPTION',
} as const

export type ApplicationType = (typeof APPLICATION_TYPES)[keyof typeof APPLICATION_TYPES]

/**
 * Display names for application types in UI.
 */
export const APPLICATION_TYPE_LABELS: Record<string, string> = {
  [APPLICATION_TYPES.FOSTER]: 'Foster',
  [APPLICATION_TYPES.ADOPTION]: 'Adopter',
}

/**
 * Colors for application type badges.
 */
export const APPLICATION_TYPE_COLORS: Record<string, string> = {
  [APPLICATION_TYPES.FOSTER]: 'bg-blue-100 text-blue-800',
  [APPLICATION_TYPES.ADOPTION]: 'bg-pink-100 text-pink-800',
}

/**
 * Get display label for application type.
 */
export function getApplicationTypeLabel(type: string): string {
  return APPLICATION_TYPE_LABELS[type] || type
}

/**
 * Get badge color classes for application type.
 */
export function getApplicationTypeColor(type: string): string {
  return APPLICATION_TYPE_COLORS[type] || 'bg-gray-100 text-gray-800'
}
