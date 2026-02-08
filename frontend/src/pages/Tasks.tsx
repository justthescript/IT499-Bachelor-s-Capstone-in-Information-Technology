import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { Layout } from '@/components/common/Layout'
import { Card, CardBody } from '@/components/common/Card'
import { Button } from '@/components/common/Button'
import api from '@/lib/api'
import { Task, TaskStatus, TaskPriority, User, Application } from '@/types'
import { formatDate, isOverdue } from '@/lib/utils'
import { useAuth } from '@/contexts/AuthContext'
import { useToast } from '@/contexts/ToastContext'
import {
  AlertCircle,
  Plus,
  X,
  Trash2,
  UserPlus,
  Tag,
  Archive,
  CheckCircle,
} from 'lucide-react'

const TASK_STATUSES: TaskStatus[] = ['Not Started', 'In Progress', 'Blocked', 'Completed']
const TASK_PRIORITIES: TaskPriority[] = ['Low', 'Medium', 'High', 'Urgent']

const SORT_OPTIONS = [
  { value: 'newest', label: 'Newest First' },
  { value: 'oldest', label: 'Oldest First' },
  { value: 'priority_high', label: 'Priority (High to Low)' },
  { value: 'priority_low', label: 'Priority (Low to High)' },
  { value: 'due_date', label: 'Due Date' },
]

function getStatusColor(status: TaskStatus): string {
  switch (status) {
    case 'Completed':
      return 'bg-green-100 text-green-800'
    case 'In Progress':
      return 'bg-blue-100 text-blue-800'
    case 'Blocked':
      return 'bg-red-100 text-red-800'
    default:
      return 'bg-gray-100 text-gray-800'
  }
}

function getPriorityColor(priority: TaskPriority): string {
  switch (priority) {
    case 'Urgent':
      return 'bg-red-100 text-red-800'
    case 'High':
      return 'bg-orange-100 text-orange-800'
    case 'Medium':
      return 'bg-yellow-100 text-yellow-800'
    default:
      return 'bg-gray-100 text-gray-800'
  }
}

interface CreateTaskModalProps {
  isOpen: boolean
  onClose: () => void
  onSubmit: (task: Partial<Task>) => void
  applications: Application[]
  users: User[]
  isSubmitting: boolean
}

function CreateTaskModal({ isOpen, onClose, onSubmit, applications, users, isSubmitting }: CreateTaskModalProps) {
  const [title, setTitle] = useState('')
  const [description, setDescription] = useState('')
  const [applicationId, setApplicationId] = useState<number | ''>('')
  const [ownerId, setOwnerId] = useState<number | ''>('')
  const [dueDate, setDueDate] = useState('')
  const [status, setStatus] = useState<TaskStatus>('Not Started')
  const [priority, setPriority] = useState<TaskPriority>('Medium')

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    onSubmit({
      title,
      description: description || undefined,
      application_id: applicationId || undefined,
      owner_user_id: ownerId || undefined,
      due_date: dueDate || undefined,
      status,
      priority,
    })
    // Reset form
    setTitle('')
    setDescription('')
    setApplicationId('')
    setOwnerId('')
    setDueDate('')
    setStatus('Not Started')
    setPriority('Medium')
  }

  if (!isOpen) return null

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto">
      <div className="flex min-h-screen items-center justify-center p-4">
        <div className="fixed inset-0 bg-black bg-opacity-25" onClick={onClose} />
        <div className="relative w-full max-w-lg rounded-lg bg-white p-6 shadow-xl">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold">Create Task</h2>
            <button onClick={onClose} className="text-gray-400 hover:text-gray-600">
              <X className="h-5 w-5" />
            </button>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700">Title *</label>
              <input
                type="text"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                required
                className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 focus:border-primary-500 focus:ring-primary-500 sm:text-sm"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700">Description</label>
              <textarea
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                rows={3}
                className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 focus:border-primary-500 focus:ring-primary-500 sm:text-sm"
              />
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700">Application</label>
                <select
                  value={applicationId}
                  onChange={(e) => setApplicationId(e.target.value ? Number(e.target.value) : '')}
                  className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 focus:border-primary-500 focus:ring-primary-500 sm:text-sm"
                >
                  <option value="">None</option>
                  {applications.map((app) => (
                    <option key={app.id} value={app.id}>
                      {app.applicant_name}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700">Assignee</label>
                <select
                  value={ownerId}
                  onChange={(e) => setOwnerId(e.target.value ? Number(e.target.value) : '')}
                  className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 focus:border-primary-500 focus:ring-primary-500 sm:text-sm"
                >
                  <option value="">Unassigned</option>
                  {users.map((user) => (
                    <option key={user.id} value={user.id}>
                      {user.full_name}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div className="grid grid-cols-3 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700">Due Date</label>
                <input
                  type="date"
                  value={dueDate}
                  onChange={(e) => setDueDate(e.target.value)}
                  className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 focus:border-primary-500 focus:ring-primary-500 sm:text-sm"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700">Status</label>
                <select
                  value={status}
                  onChange={(e) => setStatus(e.target.value as TaskStatus)}
                  className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 focus:border-primary-500 focus:ring-primary-500 sm:text-sm"
                >
                  {TASK_STATUSES.map((s) => (
                    <option key={s} value={s}>
                      {s}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700">Priority</label>
                <select
                  value={priority}
                  onChange={(e) => setPriority(e.target.value as TaskPriority)}
                  className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 focus:border-primary-500 focus:ring-primary-500 sm:text-sm"
                >
                  {TASK_PRIORITIES.map((p) => (
                    <option key={p} value={p}>
                      {p}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div className="flex justify-end gap-3 pt-4">
              <Button type="button" variant="secondary" onClick={onClose}>
                Cancel
              </Button>
              <Button type="submit" disabled={isSubmitting || !title}>
                {isSubmitting ? 'Creating...' : 'Create Task'}
              </Button>
            </div>
          </form>
        </div>
      </div>
    </div>
  )
}

export function Tasks() {
  const { user } = useAuth()
  const queryClient = useQueryClient()
  const toast = useToast()

  // Modal state
  const [isCreateModalOpen, setIsCreateModalOpen] = useState(false)

  // Filter state
  const [filterStatus, setFilterStatus] = useState<TaskStatus | ''>('')
  const [filterAssignees, setFilterAssignees] = useState<number[]>(user ? [user.id] : [])
  const [showAllAssignees, setShowAllAssignees] = useState(false)
  const [sortBy, setSortBy] = useState('newest')

  // Selection state for bulk actions
  const [selectedIds, setSelectedIds] = useState<Set<number>>(new Set())
  const [bulkStatus, setBulkStatus] = useState<TaskStatus | ''>('')
  const [bulkUserId, setBulkUserId] = useState<number | ''>('')

  // Fetch tasks
  const { data: tasks, isLoading } = useQuery<Task[]>({
    queryKey: ['tasks', filterStatus, filterAssignees, showAllAssignees, sortBy],
    queryFn: async () => {
      const params: Record<string, string | undefined> = {
        sort_by: sortBy,
      }
      if (filterStatus) {
        params.status = filterStatus
      }
      if (!showAllAssignees && filterAssignees.length > 0) {
        params.owner_user_ids = filterAssignees.join(',')
      }
      const response = await api.get('/tasks', { params })
      return response.data
    },
  })

  // Fetch users for filter and assignment
  const { data: users } = useQuery<User[]>({
    queryKey: ['users'],
    queryFn: async () => {
      const response = await api.get('/users')
      return response.data
    },
  })

  // Fetch applications for linking
  const { data: applications } = useQuery<Application[]>({
    queryKey: ['applications-for-tasks'],
    queryFn: async () => {
      const response = await api.get('/applications', { params: { limit: 200 } })
      return response.data
    },
  })

  // Create task mutation
  const createTaskMutation = useMutation({
    mutationFn: async (task: Partial<Task>) => {
      return api.post('/tasks', task)
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['tasks'] })
      setIsCreateModalOpen(false)
      toast.success('Task created', 'New task has been created successfully')
    },
    onError: (error: Error & { response?: { data?: { detail?: string } } }) => {
      toast.error('Creation failed', error.response?.data?.detail || 'An error occurred')
    },
  })

  // Update task mutation
  const updateTaskMutation = useMutation({
    mutationFn: async ({ id, data }: { id: number; data: Partial<Task> }) => {
      return api.patch(`/tasks/${id}`, data)
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['tasks'] })
      toast.success('Task updated', 'Task has been updated successfully')
    },
    onError: (error: Error & { response?: { data?: { detail?: string } } }) => {
      toast.error('Update failed', error.response?.data?.detail || 'An error occurred')
    },
  })

  // Bulk update mutation
  const bulkUpdateMutation = useMutation({
    mutationFn: async (data: {
      task_ids: number[]
      action: 'update' | 'delete' | 'archive'
      status?: TaskStatus
      owner_user_id?: number
    }) => {
      return api.post('/tasks/bulk-update', data)
    },
    onSuccess: (_, variables) => {
      queryClient.invalidateQueries({ queryKey: ['tasks'] })
      setSelectedIds(new Set())
      setBulkStatus('')
      setBulkUserId('')

      if (variables.action === 'delete') {
        toast.success('Tasks deleted', `${variables.task_ids.length} tasks deleted`)
      } else if (variables.action === 'archive') {
        toast.success('Tasks archived', `${variables.task_ids.length} tasks archived`)
      } else {
        toast.success('Tasks updated', `${variables.task_ids.length} tasks updated`)
      }
    },
    onError: (error: Error & { response?: { data?: { detail?: string } } }) => {
      toast.error('Update failed', error.response?.data?.detail || 'An error occurred')
    },
  })

  // Selection handlers
  const handleSelectAll = () => {
    if (!tasks) return
    if (selectedIds.size === tasks.length) {
      setSelectedIds(new Set())
    } else {
      setSelectedIds(new Set(tasks.map((t) => t.id)))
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

  const handleAssigneeToggle = (userId: number) => {
    if (filterAssignees.includes(userId)) {
      setFilterAssignees(filterAssignees.filter((id) => id !== userId))
    } else {
      setFilterAssignees([...filterAssignees, userId])
    }
  }

  const handleBulkStatusChange = () => {
    if (!bulkStatus || selectedIds.size === 0) return
    bulkUpdateMutation.mutate({
      task_ids: Array.from(selectedIds),
      action: 'update',
      status: bulkStatus,
    })
  }

  const handleBulkAssign = () => {
    if (!bulkUserId || selectedIds.size === 0) return
    bulkUpdateMutation.mutate({
      task_ids: Array.from(selectedIds),
      action: 'update',
      owner_user_id: Number(bulkUserId),
    })
  }

  const handleBulkArchive = () => {
    if (selectedIds.size === 0) return
    bulkUpdateMutation.mutate({
      task_ids: Array.from(selectedIds),
      action: 'archive',
    })
  }

  const handleBulkDelete = () => {
    if (selectedIds.size === 0) return
    if (!confirm(`Are you sure you want to delete ${selectedIds.size} task(s)? This cannot be undone.`)) {
      return
    }
    bulkUpdateMutation.mutate({
      task_ids: Array.from(selectedIds),
      action: 'delete',
    })
  }

  const clearFilters = () => {
    setFilterStatus('')
    setFilterAssignees(user ? [user.id] : [])
    setShowAllAssignees(false)
    setSortBy('newest')
  }

  return (
    <Layout>
      <div className="space-y-6">
        <div className="flex justify-between items-center">
          <h1 className="text-3xl font-bold text-gray-900">Tasks</h1>
          <Button onClick={() => setIsCreateModalOpen(true)}>
            <Plus className="h-4 w-4 mr-2" />
            Create Task
          </Button>
        </div>

        {/* Filters */}
        <div className="bg-white rounded-lg border border-gray-200 p-4 space-y-4">
          <div className="flex flex-wrap gap-4 items-end">
            {/* Status Filter */}
            <div className="min-w-[150px]">
              <label className="block text-sm font-medium text-gray-700 mb-1">Status</label>
              <select
                value={filterStatus}
                onChange={(e) => setFilterStatus(e.target.value as TaskStatus | '')}
                className="block w-full rounded-md border border-gray-300 px-3 py-2 text-sm focus:border-primary-500 focus:ring-primary-500"
              >
                <option value="">All Statuses</option>
                {TASK_STATUSES.map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
            </div>

            {/* Sort By */}
            <div className="min-w-[180px]">
              <label className="block text-sm font-medium text-gray-700 mb-1">Sort By</label>
              <select
                value={sortBy}
                onChange={(e) => setSortBy(e.target.value)}
                className="block w-full rounded-md border border-gray-300 px-3 py-2 text-sm focus:border-primary-500 focus:ring-primary-500"
              >
                {SORT_OPTIONS.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </div>

            {/* Clear Filters */}
            <button onClick={clearFilters} className="flex items-center gap-1 px-3 py-2 text-sm text-gray-600 hover:text-gray-900">
              <X className="h-4 w-4" />
              Reset
            </button>
          </div>

          {/* Assignee Filter */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">Assignees</label>
            <div className="flex flex-wrap items-center gap-2">
              <label className="flex items-center gap-2 text-sm">
                <input
                  type="checkbox"
                  checked={showAllAssignees}
                  onChange={(e) => setShowAllAssignees(e.target.checked)}
                  className="h-4 w-4 rounded border-gray-300 text-primary-600 focus:ring-primary-500"
                />
                Show All
              </label>
              {!showAllAssignees &&
                users?.map((u) => (
                  <label key={u.id} className="flex items-center gap-2 text-sm">
                    <input
                      type="checkbox"
                      checked={filterAssignees.includes(u.id)}
                      onChange={() => handleAssigneeToggle(u.id)}
                      className="h-4 w-4 rounded border-gray-300 text-primary-600 focus:ring-primary-500"
                    />
                    {u.full_name}
                  </label>
                ))}
            </div>
          </div>
        </div>

        {/* Bulk Actions Bar */}
        {selectedIds.size > 0 && (
          <div className="bg-primary-50 border border-primary-200 rounded-lg p-4">
            <div className="flex flex-wrap items-center gap-4">
              <span className="text-sm font-medium text-primary-700">{selectedIds.size} selected</span>

              {/* Change Status */}
              <div className="flex items-center gap-2">
                <Tag className="h-4 w-4 text-gray-500" />
                <select
                  value={bulkStatus}
                  onChange={(e) => setBulkStatus(e.target.value as TaskStatus | '')}
                  className="text-sm border border-gray-300 rounded-md px-2 py-1"
                >
                  <option value="">Change Status...</option>
                  {TASK_STATUSES.map((s) => (
                    <option key={s} value={s}>
                      {s}
                    </option>
                  ))}
                </select>
                {bulkStatus && (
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
                  {users?.map((u) => (
                    <option key={u.id} value={u.id}>
                      {u.full_name}
                    </option>
                  ))}
                </select>
                {bulkUserId && (
                  <Button size="sm" onClick={handleBulkAssign} disabled={bulkUpdateMutation.isPending}>
                    Apply
                  </Button>
                )}
              </div>

              {/* Archive */}
              <Button size="sm" variant="secondary" onClick={handleBulkArchive} disabled={bulkUpdateMutation.isPending}>
                <Archive className="h-4 w-4 mr-1" />
                Archive
              </Button>

              {/* Delete */}
              <Button size="sm" variant="danger" onClick={handleBulkDelete} disabled={bulkUpdateMutation.isPending}>
                <Trash2 className="h-4 w-4 mr-1" />
                Delete
              </Button>

              {/* Clear Selection */}
              <button onClick={() => setSelectedIds(new Set())} className="text-sm text-gray-500 hover:text-gray-700">
                Clear selection
              </button>
            </div>
          </div>
        )}

        {isLoading ? (
          <div className="text-center py-12">Loading tasks...</div>
        ) : tasks?.length === 0 ? (
          <Card>
            <CardBody className="py-12 text-center">
              <CheckCircle className="mx-auto h-12 w-12 text-gray-400" />
              <h3 className="mt-2 text-sm font-medium text-gray-900">No tasks found</h3>
              <p className="mt-1 text-sm text-gray-500">
                {filterStatus || filterAssignees.length > 0
                  ? 'Try adjusting your filters.'
                  : 'Create your first task to get started.'}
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
                          checked={tasks && tasks.length > 0 && selectedIds.size === tasks.length}
                          onChange={handleSelectAll}
                          className="h-4 w-4 text-primary-600 focus:ring-primary-500 border-gray-300 rounded"
                        />
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Task
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Status
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Priority
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Due Date
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Application
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Actions
                      </th>
                    </tr>
                  </thead>
                  <tbody className="bg-white divide-y divide-gray-200">
                    {tasks?.map((task) => (
                      <tr key={task.id} className={`hover:bg-gray-50 ${selectedIds.has(task.id) ? 'bg-primary-50' : ''}`}>
                        <td className="px-4 py-4 whitespace-nowrap">
                          <input
                            type="checkbox"
                            checked={selectedIds.has(task.id)}
                            onChange={() => handleSelectOne(task.id)}
                            className="h-4 w-4 text-primary-600 focus:ring-primary-500 border-gray-300 rounded"
                          />
                        </td>
                        <td className="px-6 py-4">
                          <div className="flex items-center">
                            {task.due_date && isOverdue(task.due_date) && task.status !== 'Completed' && (
                              <AlertCircle className="h-5 w-5 text-red-500 mr-2 flex-shrink-0" />
                            )}
                            <div>
                              <div className="text-sm font-medium text-gray-900">{task.title}</div>
                              {task.description && (
                                <div className="text-sm text-gray-500 truncate max-w-xs">{task.description}</div>
                              )}
                            </div>
                          </div>
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap">
                          <select
                            value={task.status}
                            onChange={(e) =>
                              updateTaskMutation.mutate({ id: task.id, data: { status: e.target.value as TaskStatus } })
                            }
                            className={`px-2 py-1 text-xs font-semibold rounded-full border-0 ${getStatusColor(task.status)}`}
                          >
                            {TASK_STATUSES.map((s) => (
                              <option key={s} value={s}>
                                {s}
                              </option>
                            ))}
                          </select>
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap">
                          <select
                            value={task.priority}
                            onChange={(e) =>
                              updateTaskMutation.mutate({ id: task.id, data: { priority: e.target.value as TaskPriority } })
                            }
                            className={`px-2 py-1 text-xs font-semibold rounded-full border-0 ${getPriorityColor(task.priority)}`}
                          >
                            {TASK_PRIORITIES.map((p) => (
                              <option key={p} value={p}>
                                {p}
                              </option>
                            ))}
                          </select>
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                          {task.due_date ? formatDate(task.due_date) : 'No due date'}
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm">
                          {task.application_id ? (
                            <Link to={`/applications/${task.application_id}`} className="text-primary-600 hover:text-primary-900">
                              App #{task.application_id}
                            </Link>
                          ) : (
                            <span className="text-gray-400">None</span>
                          )}
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm">
                          <button
                            onClick={() => {
                              if (confirm('Delete this task?')) {
                                bulkUpdateMutation.mutate({ task_ids: [task.id], action: 'delete' })
                              }
                            }}
                            className="text-red-600 hover:text-red-900"
                          >
                            <Trash2 className="h-4 w-4" />
                          </button>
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

      <CreateTaskModal
        isOpen={isCreateModalOpen}
        onClose={() => setIsCreateModalOpen(false)}
        onSubmit={(task) => createTaskMutation.mutate(task)}
        applications={applications || []}
        users={users || []}
        isSubmitting={createTaskMutation.isPending}
      />
    </Layout>
  )
}
