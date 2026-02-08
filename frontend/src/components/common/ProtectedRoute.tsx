import { Navigate } from 'react-router-dom'
import { useAuth } from '@/contexts/AuthContext'

interface ProtectedRouteProps {
  children: React.ReactNode
  requiredRole?: 'Admin' | 'Coordinator' | 'Volunteer' | 'Foster'
}

export function ProtectedRoute({ children, requiredRole }: ProtectedRouteProps) {
  const { user, isLoading } = useAuth()

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="text-gray-500">Loading...</div>
      </div>
    )
  }

  if (!user) {
    return <Navigate to="/login" replace />
  }

  if (requiredRole) {
    const roleHierarchy: Record<string, number> = {
      Admin: 3,
      Coordinator: 2,
      Volunteer: 1,
      Foster: 1
    }
    if (roleHierarchy[user.role] < roleHierarchy[requiredRole]) {
      return (
        <div className="min-h-screen flex items-center justify-center">
          <div className="text-red-600">You do not have permission to access this page.</div>
        </div>
      )
    }
  }

  return <>{children}</>
}
