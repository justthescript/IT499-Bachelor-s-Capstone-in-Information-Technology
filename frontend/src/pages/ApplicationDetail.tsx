import { useState } from 'react'
import { useParams } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Layout } from '@/components/common/Layout'
import { Card, CardHeader, CardBody } from '@/components/common/Card'
import { Button } from '@/components/common/Button'
import api from '@/lib/api'
import { Application, Task, ApplicationStatus as AppStatus } from '@/types'
import { formatDateTime } from '@/lib/utils'
import { useAuth } from '@/contexts/AuthContext'
import { useToast } from '@/contexts/ToastContext'

export function ApplicationDetail() {
  const { id } = useParams<{ id: string }>()
  useAuth() // Ensure user is authenticated
  const queryClient = useQueryClient()
  const toast = useToast()
  const [selectedStatusId, setSelectedStatusId] = useState<number | null>(null)
  const [notes, setNotes] = useState('')

  const { data: application, isLoading } = useQuery<Application>({
    queryKey: ['application', id],
    queryFn: async () => {
      const response = await api.get(`/applications/${id}`)
      return response.data
    },
  })

  const { data: tasks } = useQuery<Task[]>({
    queryKey: ['tasks', id],
    queryFn: async () => {
      const response = await api.get('/tasks', { params: { application_id: id } })
      return response.data
    },
  })

  const { data: statuses } = useQuery<AppStatus[]>({
    queryKey: ['statuses'],
    queryFn: async () => {
      const response = await api.get('/admin/statuses')
      return response.data
    },
  })

  const updateMutation = useMutation({
    mutationFn: async (data: {
      custom_status_id?: number
      internal_notes?: string
      scorecard_vet_check?: boolean
      scorecard_reference_1?: boolean
      scorecard_reference_2?: boolean
      scorecard_virtual_home_visit?: boolean
    }) => {
      const response = await api.patch(`/applications/${id}`, data)
      return response.data
    },
    onMutate: async (variables) => {
      // Cancel outgoing refetches
      await queryClient.cancelQueries({ queryKey: ['application', id] })

      // Snapshot previous value
      const previousApplication = queryClient.getQueryData<Application>(['application', id])

      // Optimistically update
      if (previousApplication) {
        queryClient.setQueryData<Application>(['application', id], {
          ...previousApplication,
          ...variables,
        })
      }

      return { previousApplication }
    },
    onSuccess: (data, variables) => {
      // Update with actual server data
      queryClient.setQueryData(['application', id], data)
      queryClient.invalidateQueries({ queryKey: ['tasks', id] })

      if (variables.custom_status_id) {
        toast.success('Status updated', 'Application status has been updated successfully')
      } else if (variables.internal_notes !== undefined) {
        toast.success('Notes saved', 'Internal notes have been saved successfully')
      } else if (
        variables.scorecard_vet_check !== undefined ||
        variables.scorecard_reference_1 !== undefined ||
        variables.scorecard_reference_2 !== undefined ||
        variables.scorecard_virtual_home_visit !== undefined
      ) {
        toast.success('Scorecard updated', 'Scorecard has been updated successfully')
      }
    },
    onError: (error: Error & { response?: { data?: { detail?: string } } }, _variables, context) => {
      // Rollback on error
      if (context?.previousApplication) {
        queryClient.setQueryData(['application', id], context.previousApplication)
      }
      toast.error('Update failed', error.response?.data?.detail || 'An error occurred')
    },
  })

  const handleStatusChange = () => {
    if (selectedStatusId) {
      updateMutation.mutate({ custom_status_id: selectedStatusId })
    }
  }

  const handleSaveNotes = () => {
    updateMutation.mutate({ internal_notes: notes })
  }

  if (isLoading) {
    return (
      <Layout>
        <div className="text-center py-12">Loading application...</div>
      </Layout>
    )
  }

  if (!application) {
    return (
      <Layout>
        <div className="text-center py-12">Application not found</div>
      </Layout>
    )
  }

  return (
    <Layout>
      <div className="space-y-6">
        <div className="flex justify-between items-center">
          <h1 className="text-3xl font-bold text-gray-900">{application.applicant_name}</h1>
        </div>

        {/* Application Details */}
        <Card>
          <CardHeader>
            <h2 className="text-lg font-semibold">Application Details</h2>
          </CardHeader>
          <CardBody>
            <dl className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div>
                <dt className="text-sm font-medium text-gray-500">Email</dt>
                <dd className="mt-1 text-sm text-gray-900">{application.applicant_email}</dd>
              </div>
              <div>
                <dt className="text-sm font-medium text-gray-500">Phone</dt>
                <dd className="mt-1 text-sm text-gray-900">
                  {application.applicant_phone || 'N/A'}
                </dd>
              </div>
              <div>
                <dt className="text-sm font-medium text-gray-500">Type</dt>
                <dd className="mt-1 text-sm text-gray-900">{application.application_type}</dd>
              </div>
              <div>
                <dt className="text-sm font-medium text-gray-500">Submitted</dt>
                <dd className="mt-1 text-sm text-gray-900">
                  {formatDateTime(application.submitted_at)}
                </dd>
              </div>
              {application.applying_for && (
                <div>
                  <dt className="text-sm font-medium text-gray-500">Applying For</dt>
                  <dd className="mt-1 text-sm text-gray-900">
                    <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-blue-100 text-blue-800">
                      {application.applying_for}
                    </span>
                  </dd>
                </div>
              )}
              {application.second_choice && (
                <div>
                  <dt className="text-sm font-medium text-gray-500">Second Choice</dt>
                  <dd className="mt-1 text-sm text-gray-900">
                    <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-purple-100 text-purple-800">
                      {application.second_choice}
                    </span>
                  </dd>
                </div>
              )}
              <div>
                <dt className="text-sm font-medium text-gray-500">Status</dt>
                <dd className="mt-1">
                  <div className="flex items-center space-x-2">
                    <select
                      value={selectedStatusId || application.custom_status_id || ''}
                      onChange={(e) => setSelectedStatusId(Number(e.target.value))}
                      className="block w-full border-gray-300 rounded-md shadow-sm focus:ring-primary-500 focus:border-primary-500 sm:text-sm"
                    >
                      <option value="">Select status</option>
                      {statuses?.map((status) => (
                        <option key={status.id} value={status.id}>
                          {status.name}
                        </option>
                      ))}
                    </select>
                    <Button size="sm" onClick={handleStatusChange}>
                      Update
                    </Button>
                  </div>
                </dd>
              </div>
            </dl>
          </CardBody>
        </Card>

        {/* Application Scorecard */}
        <Card>
          <CardHeader>
            <h2 className="text-lg font-semibold">Application Scorecard</h2>
          </CardHeader>
          <CardBody>
            <div className="space-y-4">
              {/* Score Display */}
              <div className="bg-gray-50 rounded-lg p-4 mb-6">
                <div className="text-center">
                  <div className="text-4xl font-bold text-primary-600">
                    {(() => {
                      const total = 4
                      const completed = [
                        application.scorecard_vet_check,
                        application.scorecard_reference_1,
                        application.scorecard_reference_2,
                        application.scorecard_virtual_home_visit,
                      ].filter(Boolean).length
                      return Math.round((completed / total) * 100)
                    })()}%
                  </div>
                  <div className="text-sm text-gray-500 mt-1">Completion Score</div>
                </div>
              </div>

              {/* Checkboxes */}
              <div className="space-y-3">
                {/* Vet Check */}
                <label className="flex items-center space-x-3 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={application.scorecard_vet_check}
                    onChange={(e) => {
                      updateMutation.mutate({ scorecard_vet_check: e.target.checked })
                    }}
                    className="h-5 w-5 text-primary-600 focus:ring-primary-500 border-gray-300 rounded"
                  />
                  <span className="text-sm font-medium text-gray-700">Vet Check</span>
                </label>

                {/* Reference 1 */}
                <label className="flex items-center space-x-3 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={application.scorecard_reference_1}
                    onChange={(e) => {
                      updateMutation.mutate({ scorecard_reference_1: e.target.checked })
                    }}
                    className="h-5 w-5 text-primary-600 focus:ring-primary-500 border-gray-300 rounded"
                  />
                  <span className="text-sm font-medium text-gray-700">
                    {(() => {
                      if (!application.custom_questions) return 'Reference 1'
                      const q50 = application.custom_questions.find((q) => q.order === 50)
                      if (q50?.answer_json) {
                        const name = typeof q50.answer_json === 'string'
                          ? q50.answer_json.replace(/^"|"$/g, '').trim()
                          : String(q50.answer_json).trim()
                        if (name && !['none', 'n/a', 'na', ''].includes(name.toLowerCase())) {
                          return `${name} Reference`
                        }
                      }
                      return 'Reference 1'
                    })()}
                  </span>
                </label>

                {/* Reference 2 */}
                <label className="flex items-center space-x-3 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={application.scorecard_reference_2}
                    onChange={(e) => {
                      updateMutation.mutate({ scorecard_reference_2: e.target.checked })
                    }}
                    className="h-5 w-5 text-primary-600 focus:ring-primary-500 border-gray-300 rounded"
                  />
                  <span className="text-sm font-medium text-gray-700">
                    {(() => {
                      if (!application.custom_questions) return 'Reference 2'
                      const q54 = application.custom_questions.find((q) => q.order === 54)
                      if (q54?.answer_json) {
                        const name = typeof q54.answer_json === 'string'
                          ? q54.answer_json.replace(/^"|"$/g, '').trim()
                          : String(q54.answer_json).trim()
                        if (name && !['none', 'n/a', 'na', ''].includes(name.toLowerCase())) {
                          return `${name} Reference`
                        }
                      }
                      return 'Reference 2'
                    })()}
                  </span>
                </label>

                {/* Virtual Home Visit */}
                <label className="flex items-center space-x-3 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={application.scorecard_virtual_home_visit}
                    onChange={(e) => {
                      updateMutation.mutate({ scorecard_virtual_home_visit: e.target.checked })
                    }}
                    className="h-5 w-5 text-primary-600 focus:ring-primary-500 border-gray-300 rounded"
                  />
                  <span className="text-sm font-medium text-gray-700">Virtual Home Visit</span>
                </label>
              </div>
            </div>
          </CardBody>
        </Card>

        {/* Application Questions & Answers */}
        {application.custom_questions && application.custom_questions.length > 0 && (
          <Card>
            <CardHeader>
              <h2 className="text-lg font-semibold">Application Questions & Answers</h2>
            </CardHeader>
            <CardBody>
              <div className="space-y-4">
                {application.custom_questions
                  .sort((a, b) => (a.order || 0) - (b.order || 0))
                  .map((qa, index) => (
                    <div key={index} className="border-b border-gray-200 pb-4 last:border-b-0">
                      <dt className="text-sm font-medium text-gray-700 mb-1">
                        {qa.order && <span className="text-gray-400 mr-2">{qa.order}.</span>}
                        {qa.question}
                      </dt>
                      <dd className="text-sm text-gray-900 ml-6">
                        {typeof qa.answer_json === 'string'
                          ? qa.answer_json.replace(/^"|"$/g, '')
                          : Array.isArray(qa.answer_json)
                          ? qa.answer_json.join(', ')
                          : qa.answer_json !== null && qa.answer_json !== undefined
                          ? String(qa.answer_json)
                          : 'No answer provided'}
                      </dd>
                    </div>
                  ))}
              </div>
            </CardBody>
          </Card>
        )}

        {/* Internal Notes */}
        <Card>
          <CardHeader>
            <h2 className="text-lg font-semibold">Internal Notes</h2>
          </CardHeader>
          <CardBody>
            <textarea
              value={notes || application.internal_notes || ''}
              onChange={(e) => setNotes(e.target.value)}
              rows={4}
              className="block w-full border-gray-300 rounded-md shadow-sm focus:ring-primary-500 focus:border-primary-500 sm:text-sm"
              placeholder="Add internal notes..."
            />
            <div className="mt-4">
              <Button onClick={handleSaveNotes}>Save Notes</Button>
            </div>
          </CardBody>
        </Card>

        {/* Tasks */}
        <Card>
          <CardHeader>
            <h2 className="text-lg font-semibold">Tasks</h2>
          </CardHeader>
          <CardBody>
            {tasks && tasks.length > 0 ? (
              <div className="space-y-3">
                {tasks.map((task) => (
                  <div
                    key={task.id}
                    className="flex items-center justify-between border-b border-gray-200 pb-3"
                  >
                    <div>
                      <p className="text-sm font-medium text-gray-900">{task.title}</p>
                      <p className="text-sm text-gray-500">{task.status}</p>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-sm text-gray-500">No tasks yet</p>
            )}
          </CardBody>
        </Card>
      </div>
    </Layout>
  )
}
