import { parseISO } from 'date-fns'
import { formatInTimeZone } from 'date-fns-tz'
import clsx, { ClassValue } from 'clsx'

const TIMEZONE = 'America/Chicago'

export function cn(...inputs: ClassValue[]) {
  return clsx(inputs)
}

export function formatDate(date: string | Date): string {
  const dateObj = typeof date === 'string' ? parseISO(date) : date
  return formatInTimeZone(dateObj, TIMEZONE, 'MMM d, yyyy')
}

export function formatDateTime(date: string | Date): string {
  const dateObj = typeof date === 'string' ? parseISO(date) : date
  return formatInTimeZone(dateObj, TIMEZONE, 'MMM d, yyyy h:mm a')
}

export function isOverdue(dueDate: string | null | undefined): boolean {
  if (!dueDate) return false
  return parseISO(dueDate) < new Date()
}

export function getStatusColor(color: string): string {
  const colorMap: Record<string, string> = {
    blue: 'bg-blue-100 text-blue-800',
    green: 'bg-green-100 text-green-800',
    yellow: 'bg-yellow-100 text-yellow-800',
    red: 'bg-red-100 text-red-800',
    orange: 'bg-orange-100 text-orange-800',
    purple: 'bg-purple-100 text-purple-800',
    gray: 'bg-gray-100 text-gray-800',
  }
  return colorMap[color] || colorMap.gray
}

export function getAvailabilityColor(availability: string): string {
  const colorMap: Record<string, string> = {
    Unavailable: 'bg-gray-100 text-gray-800',
    'Empty Foster': 'bg-blue-100 text-blue-800',
    'Available Foster': 'bg-green-100 text-green-800',
    'At Capacity': 'bg-red-100 text-red-800',
  }
  return colorMap[availability] || colorMap.Unavailable
}
