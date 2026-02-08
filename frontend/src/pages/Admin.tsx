import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Layout } from '@/components/common/Layout'
import { Card, CardHeader, CardBody } from '@/components/common/Card'
import { Button } from '@/components/common/Button'
import api from '@/lib/api'
import { ApplicationStatus, User, Role, RoleList, Permission } from '@/types'
import { getStatusColor, formatDateTime } from '@/lib/utils'
import { useToast } from '@/contexts/ToastContext'
import { useAuth } from '@/contexts/AuthContext'
import { AdminQuestionsTab } from './AdminQuestionsTab'
import { ApplicationQuestionsTab } from './ApplicationQuestionsTab'

type UserRole = 'Admin' | 'Coordinator' | 'Volunteer'
type TabType = 'statuses' | 'users' | 'roles' | 'questions' | 'foster-app' | 'adoption-app'

interface InviteUserModalProps {
  isOpen: boolean
  onClose: () => void
  onSubmit: (data: { email: string; full_name: string; phone?: string; role: UserRole }) => void
  isLoading: boolean
}

function InviteUserModal({ isOpen, onClose, onSubmit, isLoading }: InviteUserModalProps) {
  const [email, setEmail] = useState('')
  const [fullName, setFullName] = useState('')
  const [phone, setPhone] = useState('')
  const [role, setRole] = useState<UserRole>('Volunteer')

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    onSubmit({
      email,
      full_name: fullName,
      phone: phone || undefined,
      role,
    })
  }

  const handleClose = () => {
    setEmail('')
    setFullName('')
    setPhone('')
    setRole('Volunteer')
    onClose()
  }

  if (!isOpen) return null

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto">
      <div className="flex items-center justify-center min-h-screen px-4 pt-4 pb-20 text-center sm:p-0">
        <div className="fixed inset-0 transition-opacity bg-gray-500 bg-opacity-75" onClick={handleClose} />
        <div className="relative inline-block w-full max-w-md p-6 my-8 text-left align-middle transition-all transform bg-white shadow-xl rounded-lg">
          <h3 className="text-lg font-medium leading-6 text-gray-900 mb-4">Invite New User</h3>
          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Full Name *</label>
              <input
                type="text"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                required
                className="block w-full border-gray-300 rounded-md shadow-sm focus:ring-primary-500 focus:border-primary-500 sm:text-sm"
                placeholder="John Doe"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Email *</label>
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
                className="block w-full border-gray-300 rounded-md shadow-sm focus:ring-primary-500 focus:border-primary-500 sm:text-sm"
                placeholder="john@example.com"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Phone</label>
              <input
                type="tel"
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                className="block w-full border-gray-300 rounded-md shadow-sm focus:ring-primary-500 focus:border-primary-500 sm:text-sm"
                placeholder="(555) 123-4567"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Role *</label>
              <select
                value={role}
                onChange={(e) => setRole(e.target.value as UserRole)}
                className="block w-full border-gray-300 rounded-md shadow-sm focus:ring-primary-500 focus:border-primary-500 sm:text-sm"
              >
                <option value="Volunteer">Volunteer</option>
                <option value="Coordinator">Coordinator</option>
                <option value="Admin">Admin</option>
              </select>
            </div>
            <div className="flex justify-end space-x-3 mt-6">
              <Button type="button" variant="secondary" onClick={handleClose}>
                Cancel
              </Button>
              <Button type="submit" disabled={isLoading}>
                {isLoading ? 'Sending...' : 'Send Invite'}
              </Button>
            </div>
          </form>
        </div>
      </div>
    </div>
  )
}

interface RoleModalProps {
  isOpen: boolean
  onClose: () => void
  onSubmit: (data: { name: string; description?: string; permission_ids: number[] }) => void
  isLoading: boolean
  permissions: Permission[]
  editingRole?: Role | null
}

function RoleModal({ isOpen, onClose, onSubmit, isLoading, permissions, editingRole }: RoleModalProps) {
  const [name, setName] = useState(editingRole?.name || '')
  const [description, setDescription] = useState(editingRole?.description || '')
  const [selectedPermissions, setSelectedPermissions] = useState<number[]>(
    editingRole?.permissions.map((p) => p.id) || []
  )

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    onSubmit({
      name,
      description: description || undefined,
      permission_ids: selectedPermissions,
    })
  }

  const handleClose = () => {
    setName('')
    setDescription('')
    setSelectedPermissions([])
    onClose()
  }

  const togglePermission = (permissionId: number) => {
    setSelectedPermissions((prev) =>
      prev.includes(permissionId) ? prev.filter((id) => id !== permissionId) : [...prev, permissionId]
    )
  }

  const permissionsByCategory = permissions.reduce((acc, permission) => {
    if (!acc[permission.category]) {
      acc[permission.category] = []
    }
    acc[permission.category].push(permission)
    return acc
  }, {} as Record<string, Permission[]>)

  if (!isOpen) return null

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto">
      <div className="flex items-center justify-center min-h-screen px-4 pt-4 pb-20 text-center sm:p-0">
        <div className="fixed inset-0 transition-opacity bg-gray-500 bg-opacity-75" onClick={handleClose} />
        <div className="relative inline-block w-full max-w-2xl p-6 my-8 text-left align-middle transition-all transform bg-white shadow-xl rounded-lg max-h-[90vh] overflow-y-auto">
          <h3 className="text-lg font-medium leading-6 text-gray-900 mb-4">
            {editingRole ? 'Edit Role' : 'Create New Role'}
          </h3>
          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Role Name *</label>
              <input
                type="text"
                value={name}
                onChange={(e) => setName(e.target.value)}
                required
                disabled={editingRole?.is_system_role}
                className="block w-full border-gray-300 rounded-md shadow-sm focus:ring-primary-500 focus:border-primary-500 sm:text-sm disabled:bg-gray-100"
                placeholder="Content Manager"
              />
              {editingRole?.is_system_role && (
                <p className="text-xs text-gray-500 mt-1">System role names cannot be changed</p>
              )}
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Description</label>
              <textarea
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                rows={2}
                className="block w-full border-gray-300 rounded-md shadow-sm focus:ring-primary-500 focus:border-primary-500 sm:text-sm"
                placeholder="Brief description of this role's purpose"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">Permissions</label>
              <div className="border border-gray-200 rounded-md p-4 max-h-96 overflow-y-auto">
                {Object.entries(permissionsByCategory).map(([category, perms]) => (
                  <div key={category} className="mb-4 last:mb-0">
                    <h4 className="text-sm font-semibold text-gray-700 mb-2 capitalize">{category}</h4>
                    <div className="space-y-2 ml-2">
                      {perms.map((permission) => (
                        <label key={permission.id} className="flex items-start space-x-2 cursor-pointer">
                          <input
                            type="checkbox"
                            checked={selectedPermissions.includes(permission.id)}
                            onChange={() => togglePermission(permission.id)}
                            className="mt-0.5 h-4 w-4 text-primary-600 focus:ring-primary-500 border-gray-300 rounded"
                          />
                          <div className="flex-1">
                            <span className="text-sm text-gray-900">{permission.name}</span>
                            {permission.description && (
                              <p className="text-xs text-gray-500">{permission.description}</p>
                            )}
                          </div>
                        </label>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            </div>
            <div className="flex justify-end space-x-3 mt-6">
              <Button type="button" variant="secondary" onClick={handleClose}>
                Cancel
              </Button>
              <Button type="submit" disabled={isLoading}>
                {isLoading ? 'Saving...' : editingRole ? 'Update Role' : 'Create Role'}
              </Button>
            </div>
          </form>
        </div>
      </div>
    </div>
  )
}

export function Admin() {
  const queryClient = useQueryClient()
  const toast = useToast()
  const { user: currentUser } = useAuth()
  const [activeTab, setActiveTab] = useState<TabType>('statuses')
  const [newStatusName, setNewStatusName] = useState('')
  const [newStatusColor, setNewStatusColor] = useState('gray')
  const [showInviteModal, setShowInviteModal] = useState(false)
  const [editingUser, setEditingUser] = useState<User | null>(null)
  const [showRoleModal, setShowRoleModal] = useState(false)
  const [editingRole, setEditingRole] = useState<Role | null>(null)

  // Statuses queries
  const { data: statuses, isLoading: statusesLoading } = useQuery<ApplicationStatus[]>({
    queryKey: ['statuses'],
    queryFn: async () => {
      const response = await api.get('/admin/statuses')
      return response.data
    },
  })

  // Users queries
  const { data: users, isLoading: usersLoading } = useQuery<User[]>({
    queryKey: ['users'],
    queryFn: async () => {
      const response = await api.get('/users')
      return response.data
    },
  })

  // Roles queries
  const { data: roles, isLoading: rolesLoading } = useQuery<RoleList[]>({
    queryKey: ['roles'],
    queryFn: async () => {
      const response = await api.get('/roles')
      return response.data
    },
    enabled: activeTab === 'roles',
  })

  const { data: permissions } = useQuery<Permission[]>({
    queryKey: ['permissions'],
    queryFn: async () => {
      const response = await api.get('/roles/permissions')
      return response.data
    },
    enabled: activeTab === 'roles',
  })

  const { data: fullRole } = useQuery<Role>({
    queryKey: ['roles', editingRole?.id],
    queryFn: async () => {
      const response = await api.get(`/roles/${editingRole?.id}`)
      return response.data
    },
    enabled: !!editingRole,
  })

  // Status mutations
  const createStatusMutation = useMutation({
    mutationFn: async (data: { name: string; color: string; order: number }) => {
      return api.post('/admin/statuses', data)
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['statuses'] })
      setNewStatusName('')
      setNewStatusColor('gray')
      toast.success('Status created', 'New status has been created successfully')
    },
    onError: (error: Error & { response?: { data?: { detail?: string } } }) => {
      toast.error('Failed to create status', error.response?.data?.detail || 'An error occurred')
    },
  })

  const deleteStatusMutation = useMutation({
    mutationFn: async (id: number) => {
      return api.delete(`/admin/statuses/${id}`)
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['statuses'] })
      toast.success('Status deleted', 'Status has been deleted successfully')
    },
    onError: (error: Error & { response?: { data?: { detail?: string } } }) => {
      toast.error('Failed to delete status', error.response?.data?.detail || 'An error occurred')
    },
  })

  // User mutations
  const inviteUserMutation = useMutation({
    mutationFn: async (data: { email: string; full_name: string; phone?: string; role: UserRole }) => {
      return api.post('/users/invite', data)
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['users'] })
      setShowInviteModal(false)
      toast.success('User invited', 'An invitation email has been sent')
    },
    onError: (error: Error & { response?: { data?: { detail?: string } } }) => {
      toast.error('Failed to invite user', error.response?.data?.detail || 'An error occurred')
    },
  })

  const updateUserMutation = useMutation({
    mutationFn: async ({ id, data }: { id: number; data: Partial<User> }) => {
      return api.patch(`/users/${id}`, data)
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['users'] })
      setEditingUser(null)
      toast.success('User updated', 'User has been updated successfully')
    },
    onError: (error: Error & { response?: { data?: { detail?: string } } }) => {
      toast.error('Failed to update user', error.response?.data?.detail || 'An error occurred')
    },
  })

  const deleteUserMutation = useMutation({
    mutationFn: async (id: number) => {
      return api.delete(`/users/${id}`)
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['users'] })
      toast.success('User deleted', 'User has been deleted successfully')
    },
    onError: (error: Error & { response?: { data?: { detail?: string } } }) => {
      toast.error('Failed to delete user', error.response?.data?.detail || 'An error occurred')
    },
  })

  // Role mutations
  const createRoleMutation = useMutation({
    mutationFn: async (data: { name: string; description?: string; permission_ids: number[] }) => {
      return api.post('/roles', data)
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['roles'] })
      setShowRoleModal(false)
      toast.success('Role created', 'New role has been created successfully')
    },
    onError: (error: Error & { response?: { data?: { detail?: string } } }) => {
      toast.error('Failed to create role', error.response?.data?.detail || 'An error occurred')
    },
  })

  const updateRoleMutation = useMutation({
    mutationFn: async ({
      id,
      data,
    }: {
      id: number
      data: { name?: string; description?: string; permission_ids?: number[] }
    }) => {
      return api.patch(`/roles/${id}`, data)
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['roles'] })
      setShowRoleModal(false)
      setEditingRole(null)
      toast.success('Role updated', 'Role has been updated successfully')
    },
    onError: (error: Error & { response?: { data?: { detail?: string } } }) => {
      toast.error('Failed to update role', error.response?.data?.detail || 'An error occurred')
    },
  })

  const deleteRoleMutation = useMutation({
    mutationFn: async (id: number) => {
      return api.delete(`/roles/${id}`)
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['roles'] })
      toast.success('Role deleted', 'Role has been deleted successfully')
    },
    onError: (error: Error & { response?: { data?: { detail?: string } } }) => {
      toast.error('Failed to delete role', error.response?.data?.detail || 'An error occurred')
    },
  })

  const handleCreateStatus = () => {
    if (newStatusName.trim()) {
      const maxOrder = Math.max(...(statuses?.map((s) => s.order) || [0]))
      createStatusMutation.mutate({
        name: newStatusName,
        color: newStatusColor,
        order: maxOrder + 1,
      })
    }
  }

  const handleRoleSubmit = (data: { name: string; description?: string; permission_ids: number[] }) => {
    if (editingRole) {
      updateRoleMutation.mutate({ id: editingRole.id, data })
    } else {
      createRoleMutation.mutate(data)
    }
  }

  const getRoleBadgeColor = (role: string) => {
    switch (role) {
      case 'Admin':
        return 'bg-purple-100 text-purple-800'
      case 'Coordinator':
        return 'bg-blue-100 text-blue-800'
      case 'Volunteer':
        return 'bg-gray-100 text-gray-800'
      default:
        return 'bg-gray-100 text-gray-800'
    }
  }

  return (
    <Layout>
      <div className="space-y-6">
        <h1 className="text-3xl font-bold text-gray-900">Admin Settings</h1>

        {/* Tab Navigation */}
        <div className="border-b border-gray-200">
          <nav className="-mb-px flex space-x-8">
            <button
              onClick={() => setActiveTab('statuses')}
              className={`${
                activeTab === 'statuses'
                  ? 'border-primary-500 text-primary-600'
                  : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
              } whitespace-nowrap py-4 px-1 border-b-2 font-medium text-sm`}
            >
              Statuses
            </button>
            <button
              onClick={() => setActiveTab('users')}
              className={`${
                activeTab === 'users'
                  ? 'border-primary-500 text-primary-600'
                  : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
              } whitespace-nowrap py-4 px-1 border-b-2 font-medium text-sm`}
            >
              Users
            </button>
            <button
              onClick={() => setActiveTab('roles')}
              className={`${
                activeTab === 'roles'
                  ? 'border-primary-500 text-primary-600'
                  : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
              } whitespace-nowrap py-4 px-1 border-b-2 font-medium text-sm`}
            >
              Roles
            </button>
            <button
              onClick={() => setActiveTab('questions')}
              className={`${
                activeTab === 'questions'
                  ? 'border-primary-500 text-primary-600'
                  : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
              } whitespace-nowrap py-4 px-1 border-b-2 font-medium text-sm`}
            >
              Foster Profile
            </button>
            <button
              onClick={() => setActiveTab('foster-app')}
              className={`${
                activeTab === 'foster-app'
                  ? 'border-primary-500 text-primary-600'
                  : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
              } whitespace-nowrap py-4 px-1 border-b-2 font-medium text-sm`}
            >
              Foster App
            </button>
            <button
              onClick={() => setActiveTab('adoption-app')}
              className={`${
                activeTab === 'adoption-app'
                  ? 'border-primary-500 text-primary-600'
                  : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
              } whitespace-nowrap py-4 px-1 border-b-2 font-medium text-sm`}
            >
              Adoption App
            </button>
          </nav>
        </div>

        {/* Statuses Tab */}
        {activeTab === 'statuses' && (
          <Card>
            <CardHeader>
              <h2 className="text-lg font-semibold">Application Statuses</h2>
            </CardHeader>
            <CardBody>
              {statusesLoading ? (
                <div className="text-center py-4">Loading statuses...</div>
              ) : (
                <>
                  <div className="space-y-3 mb-6">
                    {statuses?.map((status) => (
                      <div
                        key={status.id}
                        className="flex items-center justify-between border-b border-gray-200 pb-3"
                      >
                        <div className="flex items-center space-x-3">
                          <span
                            className={`px-3 py-1 text-sm font-semibold rounded-full ${getStatusColor(
                              status.color
                            )}`}
                          >
                            {status.name}
                          </span>
                          <span className="text-sm text-gray-500">Order: {status.order}</span>
                          {status.is_closed && (
                            <span className="text-xs text-gray-500">(Closed)</span>
                          )}
                        </div>
                        <Button
                          variant="danger"
                          size="sm"
                          onClick={() => {
                            if (confirm(`Delete status "${status.name}"?`)) {
                              deleteStatusMutation.mutate(status.id)
                            }
                          }}
                        >
                          Delete
                        </Button>
                      </div>
                    ))}
                  </div>

                  <div className="border-t border-gray-200 pt-4">
                    <h3 className="text-sm font-medium text-gray-700 mb-3">Create New Status</h3>
                    <div className="flex items-end space-x-3">
                      <div className="flex-1">
                        <label className="block text-sm font-medium text-gray-700 mb-1">
                          Status Name
                        </label>
                        <input
                          type="text"
                          value={newStatusName}
                          onChange={(e) => setNewStatusName(e.target.value)}
                          className="block w-full border-gray-300 rounded-md shadow-sm focus:ring-primary-500 focus:border-primary-500 sm:text-sm"
                          placeholder="e.g., Interview Scheduled"
                        />
                      </div>
                      <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">Color</label>
                        <select
                          value={newStatusColor}
                          onChange={(e) => setNewStatusColor(e.target.value)}
                          className="block w-full border-gray-300 rounded-md shadow-sm focus:ring-primary-500 focus:border-primary-500 sm:text-sm"
                        >
                          <option value="gray">Gray</option>
                          <option value="blue">Blue</option>
                          <option value="green">Green</option>
                          <option value="yellow">Yellow</option>
                          <option value="orange">Orange</option>
                          <option value="red">Red</option>
                          <option value="purple">Purple</option>
                        </select>
                      </div>
                      <Button onClick={handleCreateStatus}>Create</Button>
                    </div>
                  </div>
                </>
              )}
            </CardBody>
          </Card>
        )}

        {/* Users Tab */}
        {activeTab === 'users' && (
          <Card>
            <CardHeader>
              <div className="flex justify-between items-center">
                <h2 className="text-lg font-semibold">User Management</h2>
                <Button onClick={() => setShowInviteModal(true)}>Invite User</Button>
              </div>
            </CardHeader>
            <CardBody>
              {usersLoading ? (
                <div className="text-center py-4">Loading users...</div>
              ) : (
                <div className="overflow-x-auto">
                  <table className="min-w-full divide-y divide-gray-200">
                    <thead className="bg-gray-50">
                      <tr>
                        <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                          Name
                        </th>
                        <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                          Email
                        </th>
                        <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                          Phone
                        </th>
                        <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                          Role
                        </th>
                        <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                          Status
                        </th>
                        <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                          Created
                        </th>
                        <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                          Actions
                        </th>
                      </tr>
                    </thead>
                    <tbody className="bg-white divide-y divide-gray-200">
                      {users?.map((user) => (
                        <tr key={user.id} className={!user.is_active ? 'bg-gray-50 opacity-60' : ''}>
                          <td className="px-4 py-4 whitespace-nowrap">
                            {editingUser?.id === user.id ? (
                              <input
                                type="text"
                                value={editingUser.full_name}
                                onChange={(e) => setEditingUser({ ...editingUser, full_name: e.target.value })}
                                className="block w-full border-gray-300 rounded-md shadow-sm focus:ring-primary-500 focus:border-primary-500 sm:text-sm"
                              />
                            ) : (
                              <span className="text-sm font-medium text-gray-900">{user.full_name}</span>
                            )}
                          </td>
                          <td className="px-4 py-4 whitespace-nowrap">
                            {editingUser?.id === user.id ? (
                              <input
                                type="email"
                                value={editingUser.email}
                                onChange={(e) => setEditingUser({ ...editingUser, email: e.target.value })}
                                className="block w-full border-gray-300 rounded-md shadow-sm focus:ring-primary-500 focus:border-primary-500 sm:text-sm"
                              />
                            ) : (
                              <span className="text-sm text-gray-500">{user.email}</span>
                            )}
                          </td>
                          <td className="px-4 py-4 whitespace-nowrap">
                            {editingUser?.id === user.id ? (
                              <input
                                type="tel"
                                value={editingUser.phone || ''}
                                onChange={(e) => setEditingUser({ ...editingUser, phone: e.target.value })}
                                className="block w-full border-gray-300 rounded-md shadow-sm focus:ring-primary-500 focus:border-primary-500 sm:text-sm"
                              />
                            ) : (
                              <span className="text-sm text-gray-500">{user.phone || '-'}</span>
                            )}
                          </td>
                          <td className="px-4 py-4 whitespace-nowrap">
                            {editingUser?.id === user.id ? (
                              <select
                                value={editingUser.role}
                                onChange={(e) => setEditingUser({ ...editingUser, role: e.target.value as UserRole })}
                                className="block w-full border-gray-300 rounded-md shadow-sm focus:ring-primary-500 focus:border-primary-500 sm:text-sm"
                              >
                                <option value="Volunteer">Volunteer</option>
                                <option value="Coordinator">Coordinator</option>
                                <option value="Admin">Admin</option>
                              </select>
                            ) : (
                              <span className={`px-2 py-1 text-xs font-semibold rounded-full ${getRoleBadgeColor(user.role)}`}>
                                {user.role}
                              </span>
                            )}
                          </td>
                          <td className="px-4 py-4 whitespace-nowrap">
                            {editingUser?.id === user.id ? (
                              <select
                                value={editingUser.is_active ? 'active' : 'inactive'}
                                onChange={(e) => setEditingUser({ ...editingUser, is_active: e.target.value === 'active' })}
                                className="block w-full border-gray-300 rounded-md shadow-sm focus:ring-primary-500 focus:border-primary-500 sm:text-sm"
                              >
                                <option value="active">Active</option>
                                <option value="inactive">Inactive</option>
                              </select>
                            ) : (
                              <span
                                className={`px-2 py-1 text-xs font-semibold rounded-full ${
                                  user.is_active ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'
                                }`}
                              >
                                {user.is_active ? 'Active' : 'Inactive'}
                              </span>
                            )}
                          </td>
                          <td className="px-4 py-4 whitespace-nowrap text-sm text-gray-500">
                            {formatDateTime(user.created_at)}
                          </td>
                          <td className="px-4 py-4 whitespace-nowrap text-sm">
                            {editingUser?.id === user.id ? (
                              <div className="flex space-x-2">
                                <Button
                                  size="sm"
                                  onClick={() => {
                                    updateUserMutation.mutate({
                                      id: user.id,
                                      data: {
                                        full_name: editingUser.full_name,
                                        email: editingUser.email,
                                        phone: editingUser.phone || undefined,
                                        role: editingUser.role,
                                        is_active: editingUser.is_active,
                                      },
                                    })
                                  }}
                                >
                                  Save
                                </Button>
                                <Button size="sm" variant="secondary" onClick={() => setEditingUser(null)}>
                                  Cancel
                                </Button>
                              </div>
                            ) : (
                              <div className="flex space-x-2">
                                <Button size="sm" variant="secondary" onClick={() => setEditingUser({ ...user })}>
                                  Edit
                                </Button>
                                {user.id !== currentUser?.id && (
                                  <Button
                                    size="sm"
                                    variant="danger"
                                    onClick={() => {
                                      if (confirm(`Delete user "${user.full_name}"? This cannot be undone.`)) {
                                        deleteUserMutation.mutate(user.id)
                                      }
                                    }}
                                  >
                                    Delete
                                  </Button>
                                )}
                              </div>
                            )}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </CardBody>
          </Card>
        )}

        {/* Roles Tab */}
        {activeTab === 'roles' && (
          <Card>
            <CardHeader>
              <div className="flex justify-between items-center">
                <h2 className="text-lg font-semibold">Role Management</h2>
                <Button onClick={() => setShowRoleModal(true)}>Create Role</Button>
              </div>
            </CardHeader>
            <CardBody>
              {rolesLoading ? (
                <div className="text-center py-4">Loading roles...</div>
              ) : (
                <div className="overflow-x-auto">
                  <table className="min-w-full divide-y divide-gray-200">
                    <thead className="bg-gray-50">
                      <tr>
                        <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                          Role Name
                        </th>
                        <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                          Description
                        </th>
                        <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                          Permissions
                        </th>
                        <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                          Type
                        </th>
                        <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                          Actions
                        </th>
                      </tr>
                    </thead>
                    <tbody className="bg-white divide-y divide-gray-200">
                      {roles?.map((role) => (
                        <tr key={role.id}>
                          <td className="px-4 py-4 whitespace-nowrap">
                            <span className="text-sm font-medium text-gray-900">{role.name}</span>
                          </td>
                          <td className="px-4 py-4">
                            <span className="text-sm text-gray-500">{role.description || '-'}</span>
                          </td>
                          <td className="px-4 py-4 whitespace-nowrap">
                            <span className="text-sm text-gray-900">{role.permission_count}</span>
                          </td>
                          <td className="px-4 py-4 whitespace-nowrap">
                            {role.is_system_role ? (
                              <span className="px-2 py-1 text-xs font-semibold rounded-full bg-blue-100 text-blue-800">
                                System
                              </span>
                            ) : (
                              <span className="px-2 py-1 text-xs font-semibold rounded-full bg-gray-100 text-gray-800">
                                Custom
                              </span>
                            )}
                          </td>
                          <td className="px-4 py-4 whitespace-nowrap text-sm">
                            <div className="flex space-x-2">
                              <Button
                                size="sm"
                                variant="secondary"
                                onClick={() => {
                                  setEditingRole({ id: role.id } as Role)
                                  setShowRoleModal(true)
                                }}
                              >
                                Edit
                              </Button>
                              {!role.is_system_role && (
                                <Button
                                  size="sm"
                                  variant="danger"
                                  onClick={() => {
                                    if (
                                      confirm(
                                        `Delete role "${role.name}"? Users with this role will need to be reassigned.`
                                      )
                                    ) {
                                      deleteRoleMutation.mutate(role.id)
                                    }
                                  }}
                                >
                                  Delete
                                </Button>
                              )}
                            </div>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </CardBody>
          </Card>
        )}

        {/* Foster Profile Questions Tab */}
        {activeTab === 'questions' && <AdminQuestionsTab />}

        {/* Foster Application Questions Tab */}
        {activeTab === 'foster-app' && (
          <ApplicationQuestionsTab applicationType="foster" title="Foster Application Questions" />
        )}

        {/* Adoption Application Questions Tab */}
        {activeTab === 'adoption-app' && (
          <ApplicationQuestionsTab applicationType="adoption" title="Adoption Application Questions" />
        )}
      </div>

      <InviteUserModal
        isOpen={showInviteModal}
        onClose={() => setShowInviteModal(false)}
        onSubmit={(data) => inviteUserMutation.mutate(data)}
        isLoading={inviteUserMutation.isPending}
      />

      <RoleModal
        isOpen={showRoleModal}
        onClose={() => {
          setShowRoleModal(false)
          setEditingRole(null)
        }}
        onSubmit={handleRoleSubmit}
        isLoading={createRoleMutation.isPending || updateRoleMutation.isPending}
        permissions={permissions || []}
        editingRole={fullRole || editingRole}
      />
    </Layout>
  )
}
