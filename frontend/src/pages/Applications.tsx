import { useState, useMemo } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { Layout } from '@/components/common/Layout'
import { Card, CardBody } from '@/components/common/Card'
import { Tabs, Tab } from '@/components/common/Tabs'
import { Button } from '@/components/common/Button'
import api from '@/lib/api'
import { Application, ApplicationStatus, User } from '@/types'
import { formatDate, getStatusColor } from '@/lib/utils'
import {
  APPLICATION_TYPES,
  getApplicationTypeLabel,
  getApplicationTypeColor,
} from '@/lib/constants'
import { useToast } from '@/contexts/ToastContext'
import { Search, Users, Heart, ChevronDown, X, Trash2, UserPlus, Tag } from 'lucide-react'

// Tab filter includes "all" option
const TAB_FILTERS = {
  ALL: 'all',
  ...APPLICATION_TYPES,
} as const

type ApplicationTypeFilter = (typeof TAB_FILTERS)[keyof typeof TAB_FILTERS]

interface ApplicationCounts {
  total: number
  foster: number
  adoption: number
}

interface PetNames {
  pet_names: string[]
}

// Helper function to get answer from custom questions by order
const getQuestionAnswer = (app: Application, questionOrder: number): string => {
  if (!app.custom_questions || app.custom_questions.length === 0) return '—'

  const question = app.custom_questions.find(q => q.order === questionOrder)
  if (!question || !question.answer_json) return '—'

  const answer = typeof question.answer_json === 'string'
    ? question.answer_json.replace(/^"|"$/g, '').trim()
    : String(question.answer_json)

  return answer || '—'
}

export function Applications() {
  const queryClient = useQueryClient()
  const toast = useToast()

  // Filter state
  const [search, setSearch] = useState('')
  const [activeTab, setActiveTab] = useState<ApplicationTypeFilter>(TAB_FILTERS.ALL)
  const [selectedStatusId, setSelectedStatusId] = useState<number | ''>('')
  const [selectedPetName, setSelectedPetName] = useState('')

  // Selection state for bulk actions
  const [selectedIds, setSelectedIds] = useState<Set<number>>(new Set())
  const [bulkStatusId, setBulkStatusId] = useState<number | ''>('')
  const [bulkUserId, setBulkUserId] = useState<number | ''>('')

  // Fetch applications with all filters
  const { data: applications, isLoading } = useQuery<Application[]>({
    queryKey: ['applications', search, activeTab, selectedStatusId, selectedPetName],
    queryFn: async () => {
      const params: Record<string, string | undefined> = {
        search: search || undefined,
        status_id: selectedStatusId ? String(selectedStatusId) : undefined,
        pet_name: selectedPetName || undefined,
      }
      // Only add application_type filter if not showing all
      if (activeTab !== TAB_FILTERS.ALL) {
        params.application_type = activeTab
      }
      const response = await api.get('/applications', { params })
      return response.data
    },
  })

  // Fetch counts from dedicated endpoint
  const { data: counts } = useQuery<ApplicationCounts>({
    queryKey: ['applications', 'counts', search, selectedStatusId],
    queryFn: async () => {
      const params: Record<string, string | undefined> = {
        search: search || undefined,
        status_id: selectedStatusId ? String(selectedStatusId) : undefined,
      }
      const response = await api.get('/applications/counts', { params })
      return response.data
    },
    staleTime: 10000,
  })

  // Fetch statuses for filter dropdown
  const { data: statuses } = useQuery<ApplicationStatus[]>({
    queryKey: ['statuses'],
    queryFn: async () => {
      const response = await api.get('/admin/statuses')
      return response.data
    },
  })

  // Fetch users for bulk assign
  const { data: users } = useQuery<User[]>({
    queryKey: ['users'],
    queryFn: async () => {
      const response = await api.get('/users')
      return response.data
    },
  })

  // Fetch pet names for filter dropdown
  const { data: petNames } = useQuery<PetNames>({
    queryKey: ['applications', 'pet-names'],
    queryFn: async () => {
      const response = await api.get('/applications/pet-names')
      return response.data
    },
  })

  // Bulk update mutation
  const bulkUpdateMutation = useMutation({
    mutationFn: async (data: {
      application_ids: number[]
      action: 'update' | 'delete'
      custom_status_id?: number
      assigned_user_id?: number
    }) => {
      return api.post('/applications/bulk-update', data)
    },
    onSuccess: (_, variables) => {
      queryClient.invalidateQueries({ queryKey: ['applications'] })
      setSelectedIds(new Set())
      setBulkStatusId('')
      setBulkUserId('')

      if (variables.action === 'delete') {
        toast.success('Applications deleted', `${variables.application_ids.length} applications deleted successfully`)
      } else if (variables.custom_status_id) {
        toast.success('Status updated', `${variables.application_ids.length} applications updated`)
      } else if (variables.assigned_user_id) {
        toast.success('Assignment updated', `${variables.application_ids.length} applications assigned`)
      }
    },
    onError: (error: Error & { response?: { data?: { detail?: string } } }) => {
      toast.error('Update failed', error.response?.data?.detail || 'An error occurred')
    },
  })

  const displayCounts = useMemo(() => {
    if (!counts) return { all: 0, foster: 0, adoption: 0 }
    return {
      all: counts.total,
      foster: counts.foster,
      adoption: counts.adoption,
    }
  }, [counts])

  const tabs: Tab[] = [
    { id: TAB_FILTERS.ALL, label: 'All Applications', count: displayCounts.all },
    { id: TAB_FILTERS.FOSTER, label: 'Foster Applications', count: displayCounts.foster },
    { id: TAB_FILTERS.ADOPTION, label: 'Adopter Applications', count: displayCounts.adoption },
  ]

  // Selection handlers
  const handleSelectAll = () => {
    if (!applications) return
    if (selectedIds.size === applications.length) {
      setSelectedIds(new Set())
    } else {
      setSelectedIds(new Set(applications.map((app) => app.id)))
    }
  }

  const handleSelectOne = (id: number) => {
    const newSelected = new Set(selectedIds)
    if (newSelected.has(id)) {
      newSelected.delete(id)
    } else {
      newSelected.add(id)
    }
    setSelectedIds(newSelected)
  }

  const handleBulkStatusChange = () => {
    if (!bulkStatusId || selectedIds.size === 0) return
    bulkUpdateMutation.mutate({
      application_ids: Array.from(selectedIds),
      action: 'update',
      custom_status_id: Number(bulkStatusId),
    })
  }

  const handleBulkAssign = () => {
    if (!bulkUserId || selectedIds.size === 0) return
    bulkUpdateMutation.mutate({
      application_ids: Array.from(selectedIds),
      action: 'update',
      assigned_user_id: Number(bulkUserId),
    })
  }

  const handleBulkDelete = () => {
    if (selectedIds.size === 0) return
    if (!confirm(`Are you sure you want to delete ${selectedIds.size} application(s)? This cannot be undone.`)) {
      return
    }
    bulkUpdateMutation.mutate({
      application_ids: Array.from(selectedIds),
      action: 'delete',
    })
  }

  const clearFilters = () => {
    setSearch('')
    setSelectedStatusId('')
    setSelectedPetName('')
  }

  const hasFilters = search || selectedStatusId || selectedPetName

  return (
    <Layout>
      <div className="space-y-6">
        <div className="flex justify-between items-center">
          <h1 className="text-3xl font-bold text-gray-900">Applications</h1>
        </div>

        {/* Tabs */}
        <Tabs
          tabs={tabs}
          activeTab={activeTab}
          onChange={(tabId) => setActiveTab(tabId as ApplicationTypeFilter)}
        />

        {/* Search and Filters */}
        <div className="space-y-4">
          <div className="flex flex-wrap gap-4">
            {/* Search */}
            <div className="relative flex-1 min-w-[200px]">
              <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                <Search className="h-5 w-5 text-gray-400" />
              </div>
              <input
                type="text"
                placeholder={`Search ${activeTab === TAB_FILTERS.ALL ? 'applications' : getApplicationTypeLabel(activeTab).toLowerCase() + ' applications'}...`}
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="block w-full pl-10 pr-3 py-2 border border-gray-300 rounded-md leading-5 bg-white placeholder-gray-500 focus:outline-none focus:placeholder-gray-400 focus:ring-1 focus:ring-primary-500 focus:border-primary-500 sm:text-sm"
              />
            </div>

            {/* Status Filter */}
            <div className="relative min-w-[180px]">
              <select
                value={selectedStatusId}
                onChange={(e) => setSelectedStatusId(e.target.value ? Number(e.target.value) : '')}
                className="block w-full pl-3 pr-10 py-2 text-base border border-gray-300 rounded-md focus:outline-none focus:ring-primary-500 focus:border-primary-500 sm:text-sm appearance-none bg-white"
              >
                <option value="">All Statuses</option>
                {statuses?.map((status) => (
                  <option key={status.id} value={status.id}>
                    {status.name}
                  </option>
                ))}
              </select>
              <div className="absolute inset-y-0 right-0 flex items-center pr-2 pointer-events-none">
                <ChevronDown className="h-4 w-4 text-gray-400" />
              </div>
            </div>

            {/* Pet Name Filter (searches both applying_for and second_choice) */}
            <div className="relative min-w-[180px]">
              <select
                value={selectedPetName}
                onChange={(e) => setSelectedPetName(e.target.value)}
                className="block w-full pl-3 pr-10 py-2 text-base border border-gray-300 rounded-md focus:outline-none focus:ring-primary-500 focus:border-primary-500 sm:text-sm appearance-none bg-white"
              >
                <option value="">All Pets</option>
                {petNames?.pet_names.map((name) => (
                  <option key={name} value={name}>
                    {name}
                  </option>
                ))}
              </select>
              <div className="absolute inset-y-0 right-0 flex items-center pr-2 pointer-events-none">
                <ChevronDown className="h-4 w-4 text-gray-400" />
              </div>
            </div>

            {/* Clear Filters */}
            {hasFilters && (
              <button
                onClick={clearFilters}
                className="flex items-center gap-1 px-3 py-2 text-sm text-gray-600 hover:text-gray-900"
              >
                <X className="h-4 w-4" />
                Clear
              </button>
            )}
          </div>

          {/* Bulk Actions Bar */}
          {selectedIds.size > 0 && (
            <div className="bg-primary-50 border border-primary-200 rounded-lg p-4">
              <div className="flex flex-wrap items-center gap-4">
                <span className="text-sm font-medium text-primary-700">
                  {selectedIds.size} selected
                </span>

                {/* Change Status */}
                <div className="flex items-center gap-2">
                  <Tag className="h-4 w-4 text-gray-500" />
                  <select
                    value={bulkStatusId}
                    onChange={(e) => setBulkStatusId(e.target.value ? Number(e.target.value) : '')}
                    className="text-sm border border-gray-300 rounded-md px-2 py-1"
                  >
                    <option value="">Change Status...</option>
                    {statuses?.map((status) => (
                      <option key={status.id} value={status.id}>
                        {status.name}
                      </option>
                    ))}
                  </select>
                  {bulkStatusId && (
                    <Button size="sm" onClick={handleBulkStatusChange} disabled={bulkUpdateMutation.isPending}>
                      Apply
                    </Button>
                  )}
                </div>

                {/* Assign to User */}
                <div className="flex items-center gap-2">
                  <UserPlus className="h-4 w-4 text-gray-500" />
                  <select
                    value={bulkUserId}
                    onChange={(e) => setBulkUserId(e.target.value ? Number(e.target.value) : '')}
                    className="text-sm border border-gray-300 rounded-md px-2 py-1"
                  >
                    <option value="">Assign to...</option>
                    {users?.map((user) => (
                      <option key={user.id} value={user.id}>
                        {user.full_name}
                      </option>
                    ))}
                  </select>
                  {bulkUserId && (
                    <Button size="sm" onClick={handleBulkAssign} disabled={bulkUpdateMutation.isPending}>
                      Apply
                    </Button>
                  )}
                </div>

                {/* Delete */}
                <Button
                  size="sm"
                  variant="danger"
                  onClick={handleBulkDelete}
                  disabled={bulkUpdateMutation.isPending}
                >
                  <Trash2 className="h-4 w-4 mr-1" />
                  Delete
                </Button>

                {/* Clear Selection */}
                <button
                  onClick={() => setSelectedIds(new Set())}
                  className="text-sm text-gray-500 hover:text-gray-700"
                >
                  Clear selection
                </button>
              </div>
            </div>
          )}
        </div>

        {isLoading ? (
          <div className="text-center py-12">Loading applications...</div>
        ) : applications?.length === 0 ? (
          <Card>
            <CardBody className="py-12 text-center">
              <div className="mx-auto h-12 w-12 text-gray-400">
                {activeTab === TAB_FILTERS.FOSTER ? (
                  <Users className="h-12 w-12" />
                ) : activeTab === TAB_FILTERS.ADOPTION ? (
                  <Heart className="h-12 w-12" />
                ) : (
                  <Search className="h-12 w-12" />
                )}
              </div>
              <h3 className="mt-2 text-sm font-medium text-gray-900">No applications found</h3>
              <p className="mt-1 text-sm text-gray-500">
                {hasFilters
                  ? 'Try adjusting your filters.'
                  : activeTab === TAB_FILTERS.ALL
                    ? 'No applications have been synced yet.'
                    : `No ${getApplicationTypeLabel(activeTab).toLowerCase()} applications available.`}
              </p>
            </CardBody>
          </Card>
        ) : (
          <Card>
            <CardBody className="p-0">
              <div className="overflow-x-auto">
                <table className="min-w-full divide-y divide-gray-200">
                  <thead className="bg-gray-50">
                    <tr>
                      <th className="px-4 py-3 text-left">
                        <input
                          type="checkbox"
                          checked={(applications?.length ?? 0) > 0 && selectedIds.size === (applications?.length ?? 0)}
                          onChange={handleSelectAll}
                          className="h-4 w-4 text-primary-600 focus:ring-primary-500 border-gray-300 rounded"
                        />
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Applicant
                      </th>
                      {activeTab === TAB_FILTERS.ALL && (
                        <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                          Type
                        </th>
                      )}
                      {activeTab === TAB_FILTERS.FOSTER ? (
                        <>
                          <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                            Has Pets
                          </th>
                          <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                            Pets Altered
                          </th>
                        </>
                      ) : activeTab === TAB_FILTERS.ADOPTION ? (
                        <>
                          <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                            Applying For
                          </th>
                          <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                            Second Choice
                          </th>
                        </>
                      ) : (
                        <>
                          <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                            Info 1
                          </th>
                          <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                            Info 2
                          </th>
                        </>
                      )}
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Status
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Submitted
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Assigned To
                      </th>
                    </tr>
                  </thead>
                  <tbody className="bg-white divide-y divide-gray-200">
                    {applications?.map((app) => (
                      <tr key={app.id} className={`hover:bg-gray-50 ${selectedIds.has(app.id) ? 'bg-primary-50' : ''}`}>
                        <td className="px-4 py-4 whitespace-nowrap">
                          <input
                            type="checkbox"
                            checked={selectedIds.has(app.id)}
                            onChange={() => handleSelectOne(app.id)}
                            className="h-4 w-4 text-primary-600 focus:ring-primary-500 border-gray-300 rounded"
                          />
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap">
                          <Link
                            to={`/applications/${app.id}`}
                            className="text-sm font-medium text-primary-600 hover:text-primary-900"
                          >
                            {app.applicant_name}
                          </Link>
                          <div className="text-sm text-gray-500">{app.applicant_email}</div>
                        </td>
                        {activeTab === TAB_FILTERS.ALL && (
                          <td className="px-6 py-4 whitespace-nowrap">
                            <span
                              className={`px-2 inline-flex text-xs leading-5 font-semibold rounded-full ${getApplicationTypeColor(app.application_type)}`}
                            >
                              {getApplicationTypeLabel(app.application_type)}
                            </span>
                          </td>
                        )}
                        {activeTab === TAB_FILTERS.FOSTER || (activeTab === TAB_FILTERS.ALL && app.application_type === 'FOSTER') ? (
                          <>
                            {/* Question 6: Do you currently have any pets? */}
                            <td className="px-6 py-4 whitespace-nowrap">
                              <span className="text-sm text-gray-900">{getQuestionAnswer(app, 6)}</span>
                            </td>
                            {/* Question 8: Are your current pets altered? */}
                            <td className="px-6 py-4 whitespace-nowrap">
                              <span className="text-sm text-gray-900">{getQuestionAnswer(app, 8)}</span>
                            </td>
                          </>
                        ) : (
                          <>
                            <td className="px-6 py-4 whitespace-nowrap">
                              {app.applying_for ? (
                                <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-blue-100 text-blue-800">
                                  {app.applying_for}
                                </span>
                              ) : (
                                <span className="text-sm text-gray-400">General</span>
                              )}
                            </td>
                            <td className="px-6 py-4 whitespace-nowrap">
                              {app.second_choice ? (
                                <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-purple-100 text-purple-800">
                                  {app.second_choice}
                                </span>
                              ) : (
                                <span className="text-sm text-gray-400">—</span>
                              )}
                            </td>
                          </>
                        )}
                        <td className="px-6 py-4 whitespace-nowrap">
                          {app.custom_status ? (
                            <span
                              className={`px-2 inline-flex text-xs leading-5 font-semibold rounded-full ${getStatusColor(
                                app.custom_status.color
                              )}`}
                            >
                              {app.custom_status.name}
                            </span>
                          ) : (
                            <span className="text-sm text-gray-400">No status</span>
                          )}
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                          {formatDate(app.submitted_at)}
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                          {app.assigned_user?.full_name || 'Unassigned'}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </CardBody>
          </Card>
        )}
      </div>
    </Layout>
  )
}
