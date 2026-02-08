import { useParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { Layout } from '@/components/common/Layout'
import { Card, CardHeader, CardBody } from '@/components/common/Card'
import api from '@/lib/api'
import { Foster, Assignment } from '@/types'
import { formatDate, getAvailabilityColor } from '@/lib/utils'

export function FosterDetail() {
  const { id } = useParams<{ id: string }>()

  const { data: foster, isLoading } = useQuery<Foster>({
    queryKey: ['foster', id],
    queryFn: async () => {
      const response = await api.get(`/fosters/${id}`)
      return response.data
    },
  })

  const { data: assignments } = useQuery<Assignment[]>({
    queryKey: ['assignments', id],
    queryFn: async () => {
      const response = await api.get('/assignments', { params: { foster_id: id } })
      return response.data
    },
  })

  if (isLoading) {
    return (
      <Layout>
        <div className="text-center py-12">Loading foster...</div>
      </Layout>
    )
  }

  if (!foster) {
    return (
      <Layout>
        <div className="text-center py-12">Foster not found</div>
      </Layout>
    )
  }

  return (
    <Layout>
      <div className="space-y-6">
        <h1 className="text-3xl font-bold text-gray-900">{foster.name}</h1>

        {/* Foster Details */}
        <Card>
          <CardHeader>
            <h2 className="text-lg font-semibold">Foster Information</h2>
          </CardHeader>
          <CardBody>
            <dl className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div>
                <dt className="text-sm font-medium text-gray-500">Email</dt>
                <dd className="mt-1 text-sm text-gray-900">{foster.email}</dd>
              </div>
              <div>
                <dt className="text-sm font-medium text-gray-500">Phone</dt>
                <dd className="mt-1 text-sm text-gray-900">{foster.phone || 'N/A'}</dd>
              </div>
              <div>
                <dt className="text-sm font-medium text-gray-500">Status</dt>
                <dd className="mt-1 text-sm text-gray-900">{foster.foster_status}</dd>
              </div>
              <div>
                <dt className="text-sm font-medium text-gray-500">Availability</dt>
                <dd className="mt-1">
                  <span
                    className={`px-2 inline-flex text-xs leading-5 font-semibold rounded-full ${getAvailabilityColor(
                      foster.availability
                    )}`}
                  >
                    {foster.availability}
                  </span>
                </dd>
              </div>
              <div>
                <dt className="text-sm font-medium text-gray-500">Capacity</dt>
                <dd className="mt-1 text-sm text-gray-900">{foster.capacity_max}</dd>
              </div>
              <div>
                <dt className="text-sm font-medium text-gray-500">Last Profile Update</dt>
                <dd className="mt-1 text-sm text-gray-900">
                  {foster.last_profile_update ? formatDate(foster.last_profile_update) : 'Never'}
                </dd>
              </div>
            </dl>
          </CardBody>
        </Card>

        {/* Important Notes */}
        {foster.important_notes && (
          <Card>
            <CardHeader>
              <h2 className="text-lg font-semibold">Important Notes</h2>
            </CardHeader>
            <CardBody>
              <p className="text-sm text-gray-900 whitespace-pre-wrap">{foster.important_notes}</p>
            </CardBody>
          </Card>
        )}

        {/* Preferences */}
        {foster.preferences && (
          <Card>
            <CardHeader>
              <h2 className="text-lg font-semibold">Preferences</h2>
            </CardHeader>
            <CardBody>
              <pre className="text-sm text-gray-900">{JSON.stringify(foster.preferences, null, 2)}</pre>
            </CardBody>
          </Card>
        )}

        {/* Assignment History */}
        <Card>
          <CardHeader>
            <h2 className="text-lg font-semibold">Assignment History</h2>
          </CardHeader>
          <CardBody>
            {assignments && assignments.length > 0 ? (
              <div className="space-y-3">
                {assignments.map((assignment) => (
                  <div
                    key={assignment.id}
                    className="flex items-center justify-between border-b border-gray-200 pb-3"
                  >
                    <div>
                      <p className="text-sm font-medium text-gray-900">Pet ID: {assignment.pet_id}</p>
                      <p className="text-sm text-gray-500">
                        {formatDate(assignment.start_date)} - {assignment.end_date ? formatDate(assignment.end_date) : 'Present'}
                      </p>
                    </div>
                    <span className="text-sm font-medium text-gray-700">{assignment.status}</span>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-sm text-gray-500">No assignments yet</p>
            )}
          </CardBody>
        </Card>
      </div>
    </Layout>
  )
}
