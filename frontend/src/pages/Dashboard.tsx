import { useQuery } from '@tanstack/react-query'
import { Layout } from '@/components/common/Layout'
import { Card, CardHeader, CardBody } from '@/components/common/Card'
import api from '@/lib/api'
import { DashboardKPIs } from '@/types'
import { AlertCircle, Users, FileText } from 'lucide-react'

export function Dashboard() {
  const { data: kpis, isLoading } = useQuery<DashboardKPIs>({
    queryKey: ['dashboard-kpis'],
    queryFn: async () => {
      const response = await api.get('/dashboard/kpis')
      return response.data
    },
  })

  if (isLoading) {
    return (
      <Layout>
        <div className="text-center py-12">Loading dashboard...</div>
      </Layout>
    )
  }

  return (
    <Layout>
      <div className="space-y-6">
        <h1 className="text-3xl font-bold text-gray-900">Dashboard</h1>

        {/* KPI Cards */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <Card>
            <CardBody className="flex items-center">
              <div className="flex-shrink-0 bg-blue-100 rounded-lg p-3">
                <FileText className="h-6 w-6 text-blue-600" />
              </div>
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-600">Total Applications</p>
                <p className="text-2xl font-bold text-gray-900">{kpis?.total_applications || 0}</p>
              </div>
            </CardBody>
          </Card>

          <Card>
            <CardBody className="flex items-center">
              <div className="flex-shrink-0 bg-green-100 rounded-lg p-3">
                <Users className="h-6 w-6 text-green-600" />
              </div>
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-600">Active Fosters</p>
                <p className="text-2xl font-bold text-gray-900">
                  {kpis?.total_active_fosters || 0}
                </p>
              </div>
            </CardBody>
          </Card>

          <Card>
            <CardBody className="flex items-center">
              <div className="flex-shrink-0 bg-red-100 rounded-lg p-3">
                <AlertCircle className="h-6 w-6 text-red-600" />
              </div>
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-600">Overdue Tasks</p>
                <p className="text-2xl font-bold text-gray-900">
                  {kpis?.overdue_tasks_count || 0}
                </p>
              </div>
            </CardBody>
          </Card>
        </div>

        {/* Applications by Status */}
        <Card>
          <CardHeader>
            <h2 className="text-lg font-semibold text-gray-900">Applications by Status</h2>
          </CardHeader>
          <CardBody>
            <div className="space-y-3">
              {kpis?.applications_by_status.map((item) => (
                <div key={item.status} className="flex items-center justify-between">
                  <span className="text-sm font-medium text-gray-700">{item.status}</span>
                  <span className="text-sm font-bold text-gray-900">{item.count}</span>
                </div>
              ))}
            </div>
          </CardBody>
        </Card>

        {/* Fosters by Availability */}
        <Card>
          <CardHeader>
            <h2 className="text-lg font-semibold text-gray-900">Fosters by Availability</h2>
          </CardHeader>
          <CardBody>
            <div className="space-y-3">
              {kpis?.fosters_by_availability.map((item) => (
                <div key={item.availability} className="flex items-center justify-between">
                  <span className="text-sm font-medium text-gray-700">{item.availability}</span>
                  <span className="text-sm font-bold text-gray-900">{item.count}</span>
                </div>
              ))}
            </div>
          </CardBody>
        </Card>
      </div>
    </Layout>
  )
}
