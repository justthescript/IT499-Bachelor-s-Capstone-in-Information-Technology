import { useState } from 'react'
import { useParams, useNavigate, Link } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Layout } from '@/components/common/Layout'
import { Card, CardHeader, CardBody } from '@/components/common/Card'
import { Button } from '@/components/common/Button'
import api from '@/lib/api'
import { Pet, PetEvent, Application } from '@/types'
import { formatDateTime, formatDate, getStatusColor } from '@/lib/utils'
import { useToast } from '@/contexts/ToastContext'
import { useAuth } from '@/contexts/AuthContext'

interface AddEventModalProps {
  isOpen: boolean
  onClose: () => void
  onSubmit: (data: Partial<PetEvent>) => void
  isLoading: boolean
}

function AddEventModal({ isOpen, onClose, onSubmit, isLoading }: AddEventModalProps) {
  const [title, setTitle] = useState('')
  const [description, setDescription] = useState('')
  const [eventType, setEventType] = useState<'medical' | 'appointment' | 'reminder' | 'other'>('other')
  const [eventDate, setEventDate] = useState('')
  const [reminderDate, setReminderDate] = useState('')

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    onSubmit({
      title,
      description: description || undefined,
      event_type: eventType,
      event_date: new Date(eventDate).toISOString(),
      reminder_date: reminderDate ? new Date(reminderDate).toISOString() : undefined,
    })
  }

  const handleClose = () => {
    setTitle('')
    setDescription('')
    setEventType('other')
    setEventDate('')
    setReminderDate('')
    onClose()
  }

  if (!isOpen) return null

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto">
      <div className="flex items-center justify-center min-h-screen px-4 pt-4 pb-20 text-center sm:p-0">
        <div className="fixed inset-0 transition-opacity bg-gray-500 bg-opacity-75" onClick={handleClose} />
        <div className="relative inline-block w-full max-w-md p-6 my-8 text-left align-middle transition-all transform bg-white shadow-xl rounded-lg">
          <h3 className="text-lg font-medium leading-6 text-gray-900 mb-4">Add Event</h3>
          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Title *</label>
              <input
                type="text"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                required
                className="block w-full border-gray-300 rounded-md shadow-sm focus:ring-primary-500 focus:border-primary-500 sm:text-sm"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Type</label>
              <select
                value={eventType}
                onChange={(e) => setEventType(e.target.value as typeof eventType)}
                className="block w-full border-gray-300 rounded-md shadow-sm focus:ring-primary-500 focus:border-primary-500 sm:text-sm"
              >
                <option value="medical">Medical</option>
                <option value="appointment">Appointment</option>
                <option value="reminder">Reminder</option>
                <option value="other">Other</option>
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Event Date *</label>
              <input
                type="datetime-local"
                value={eventDate}
                onChange={(e) => setEventDate(e.target.value)}
                required
                className="block w-full border-gray-300 rounded-md shadow-sm focus:ring-primary-500 focus:border-primary-500 sm:text-sm"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Reminder Date</label>
              <input
                type="datetime-local"
                value={reminderDate}
                onChange={(e) => setReminderDate(e.target.value)}
                className="block w-full border-gray-300 rounded-md shadow-sm focus:ring-primary-500 focus:border-primary-500 sm:text-sm"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Description</label>
              <textarea
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                rows={3}
                className="block w-full border-gray-300 rounded-md shadow-sm focus:ring-primary-500 focus:border-primary-500 sm:text-sm"
              />
            </div>
            <div className="flex justify-end space-x-3 mt-6">
              <Button type="button" variant="secondary" onClick={handleClose}>
                Cancel
              </Button>
              <Button type="submit" disabled={isLoading}>
                {isLoading ? 'Adding...' : 'Add Event'}
              </Button>
            </div>
          </form>
        </div>
      </div>
    </div>
  )
}

export function PetDetail() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const toast = useToast()
  const { user } = useAuth()

  const [isEditing, setIsEditing] = useState(false)
  const [showAddEventModal, setShowAddEventModal] = useState(false)
  const [editData, setEditData] = useState<Partial<Pet>>({})

  const isCoordinator = user?.role === 'Admin' || user?.role === 'Coordinator'

  const { data: pet, isLoading } = useQuery<Pet & { events: PetEvent[] }>({
    queryKey: ['pet', id],
    queryFn: async () => {
      const response = await api.get(`/pets/${id}`)
      return response.data
    },
  })

  const { data: applications } = useQuery<Application[]>({
    queryKey: ['pet-applications', id],
    queryFn: async () => {
      const response = await api.get(`/pets/${id}/applications`)
      return response.data
    },
    enabled: !!id,
  })

  const updatePetMutation = useMutation({
    mutationFn: async (data: Partial<Pet>) => {
      return api.patch(`/pets/${id}`, data)
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['pet', id] })
      setIsEditing(false)
      toast.success('Pet updated', 'Pet information has been updated successfully')
    },
    onError: (error: Error & { response?: { data?: { detail?: string } } }) => {
      toast.error('Update failed', error.response?.data?.detail || 'An error occurred')
    },
  })

  const deletePetMutation = useMutation({
    mutationFn: async () => {
      return api.delete(`/pets/${id}`)
    },
    onSuccess: () => {
      toast.success('Pet deleted', 'Pet has been deleted successfully')
      navigate('/pets')
    },
    onError: (error: Error & { response?: { data?: { detail?: string } } }) => {
      toast.error('Delete failed', error.response?.data?.detail || 'An error occurred')
    },
  })

  const addEventMutation = useMutation({
    mutationFn: async (data: Partial<PetEvent>) => {
      return api.post(`/pets/${id}/events`, { ...data, pet_id: Number(id) })
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['pet', id] })
      setShowAddEventModal(false)
      toast.success('Event added', 'Event has been added successfully')
    },
    onError: (error: Error & { response?: { data?: { detail?: string } } }) => {
      toast.error('Failed to add event', error.response?.data?.detail || 'An error occurred')
    },
  })

  const updateEventMutation = useMutation({
    mutationFn: async ({ eventId, data }: { eventId: number; data: Partial<PetEvent> }) => {
      return api.patch(`/pets/${id}/events/${eventId}`, data)
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['pet', id] })
      toast.success('Event updated', 'Event has been updated successfully')
    },
    onError: (error: Error & { response?: { data?: { detail?: string } } }) => {
      toast.error('Failed to update event', error.response?.data?.detail || 'An error occurred')
    },
  })

  const deleteEventMutation = useMutation({
    mutationFn: async (eventId: number) => {
      return api.delete(`/pets/${id}/events/${eventId}`)
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['pet', id] })
      toast.success('Event deleted', 'Event has been deleted successfully')
    },
    onError: (error: Error & { response?: { data?: { detail?: string } } }) => {
      toast.error('Failed to delete event', error.response?.data?.detail || 'An error occurred')
    },
  })

  const handleStartEdit = () => {
    if (pet) {
      setEditData({
        name: pet.name,
        species: pet.species,
        breed: pet.breed,
        color: pet.color,
        gender: pet.gender,
        weight_lbs: pet.weight_lbs,
        status: pet.status,
        location: pet.location,
        description: pet.description,
        special_needs: pet.special_needs,
      })
      setIsEditing(true)
    }
  }

  const handleSave = () => {
    updatePetMutation.mutate(editData)
  }

  const handleDelete = () => {
    if (confirm('Delete this pet? This cannot be undone.')) {
      deletePetMutation.mutate()
    }
  }

  const getEventTypeColor = (type: string) => {
    switch (type) {
      case 'medical':
        return 'bg-red-100 text-red-800 border-red-200'
      case 'appointment':
        return 'bg-blue-100 text-blue-800 border-blue-200'
      case 'reminder':
        return 'bg-yellow-100 text-yellow-800 border-yellow-200'
      default:
        return 'bg-gray-100 text-gray-800 border-gray-200'
    }
  }

  const getPetStatusColor = (status: string) => {
    switch (status.toLowerCase()) {
      case 'available':
        return 'bg-green-100 text-green-800'
      case 'adopted':
        return 'bg-blue-100 text-blue-800'
      case 'fostered':
        return 'bg-purple-100 text-purple-800'
      case 'on hold':
        return 'bg-yellow-100 text-yellow-800'
      case 'medical hold':
        return 'bg-red-100 text-red-800'
      default:
        return 'bg-gray-100 text-gray-800'
    }
  }

  if (isLoading) {
    return (
      <Layout>
        <div className="text-center py-12">Loading pet...</div>
      </Layout>
    )
  }

  if (!pet) {
    return (
      <Layout>
        <div className="text-center py-12">Pet not found</div>
      </Layout>
    )
  }

  // Group events by month for calendar-like display
  const groupedEvents = pet.events?.reduce((acc, event) => {
    const date = new Date(event.event_date)
    const monthYear = date.toLocaleDateString('en-US', { month: 'long', year: 'numeric' })
    if (!acc[monthYear]) {
      acc[monthYear] = []
    }
    acc[monthYear].push(event)
    return acc
  }, {} as Record<string, PetEvent[]>) || {}

  return (
    <Layout>
      <div className="space-y-6">
        <div className="flex justify-between items-center">
          <div>
            <Button variant="secondary" onClick={() => navigate('/pets')} className="mb-4">
              Back to Pets
            </Button>
            <h1 className="text-3xl font-bold text-gray-900">{pet.name}</h1>
            <span className={`mt-2 inline-block px-3 py-1 text-sm font-semibold rounded-full ${getPetStatusColor(pet.status)}`}>
              {pet.status}
            </span>
          </div>
          {isCoordinator && !isEditing && (
            <div className="flex space-x-2">
              <Button variant="secondary" onClick={handleStartEdit}>
                Edit
              </Button>
              <Button variant="danger" onClick={handleDelete}>
                Delete
              </Button>
            </div>
          )}
        </div>

        {/* Pet Details */}
        <Card>
          <CardHeader>
            <div className="flex justify-between items-center">
              <h2 className="text-lg font-semibold">Pet Information</h2>
              {isEditing && (
                <div className="flex space-x-2">
                  <Button size="sm" variant="secondary" onClick={() => setIsEditing(false)}>
                    Cancel
                  </Button>
                  <Button size="sm" onClick={handleSave} disabled={updatePetMutation.isPending}>
                    {updatePetMutation.isPending ? 'Saving...' : 'Save'}
                  </Button>
                </div>
              )}
            </div>
          </CardHeader>
          <CardBody>
            {isEditing ? (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Name</label>
                  <input
                    type="text"
                    value={editData.name || ''}
                    onChange={(e) => setEditData({ ...editData, name: e.target.value })}
                    className="block w-full border-gray-300 rounded-md shadow-sm focus:ring-primary-500 focus:border-primary-500 sm:text-sm"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Species</label>
                  <select
                    value={editData.species || ''}
                    onChange={(e) => setEditData({ ...editData, species: e.target.value })}
                    className="block w-full border-gray-300 rounded-md shadow-sm focus:ring-primary-500 focus:border-primary-500 sm:text-sm"
                  >
                    <option value="Dog">Dog</option>
                    <option value="Cat">Cat</option>
                    <option value="Other">Other</option>
                  </select>
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Breed</label>
                  <input
                    type="text"
                    value={editData.breed || ''}
                    onChange={(e) => setEditData({ ...editData, breed: e.target.value })}
                    className="block w-full border-gray-300 rounded-md shadow-sm focus:ring-primary-500 focus:border-primary-500 sm:text-sm"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Color</label>
                  <input
                    type="text"
                    value={editData.color || ''}
                    onChange={(e) => setEditData({ ...editData, color: e.target.value })}
                    className="block w-full border-gray-300 rounded-md shadow-sm focus:ring-primary-500 focus:border-primary-500 sm:text-sm"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Gender</label>
                  <select
                    value={editData.gender || ''}
                    onChange={(e) => setEditData({ ...editData, gender: e.target.value })}
                    className="block w-full border-gray-300 rounded-md shadow-sm focus:ring-primary-500 focus:border-primary-500 sm:text-sm"
                  >
                    <option value="">Select</option>
                    <option value="Male">Male</option>
                    <option value="Female">Female</option>
                  </select>
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Weight (lbs)</label>
                  <input
                    type="number"
                    value={editData.weight_lbs || ''}
                    onChange={(e) => setEditData({ ...editData, weight_lbs: parseFloat(e.target.value) })}
                    className="block w-full border-gray-300 rounded-md shadow-sm focus:ring-primary-500 focus:border-primary-500 sm:text-sm"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Status</label>
                  <select
                    value={editData.status || ''}
                    onChange={(e) => setEditData({ ...editData, status: e.target.value })}
                    className="block w-full border-gray-300 rounded-md shadow-sm focus:ring-primary-500 focus:border-primary-500 sm:text-sm"
                  >
                    <option value="Available">Available</option>
                    <option value="Adopted">Adopted</option>
                    <option value="Fostered">Fostered</option>
                    <option value="On Hold">On Hold</option>
                    <option value="Medical Hold">Medical Hold</option>
                  </select>
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Location</label>
                  <input
                    type="text"
                    value={editData.location || ''}
                    onChange={(e) => setEditData({ ...editData, location: e.target.value })}
                    className="block w-full border-gray-300 rounded-md shadow-sm focus:ring-primary-500 focus:border-primary-500 sm:text-sm"
                  />
                </div>
                <div className="md:col-span-2">
                  <label className="block text-sm font-medium text-gray-700 mb-1">Description</label>
                  <textarea
                    value={editData.description || ''}
                    onChange={(e) => setEditData({ ...editData, description: e.target.value })}
                    rows={3}
                    className="block w-full border-gray-300 rounded-md shadow-sm focus:ring-primary-500 focus:border-primary-500 sm:text-sm"
                  />
                </div>
                <div className="md:col-span-2">
                  <label className="block text-sm font-medium text-gray-700 mb-1">Special Needs</label>
                  <textarea
                    value={editData.special_needs || ''}
                    onChange={(e) => setEditData({ ...editData, special_needs: e.target.value })}
                    rows={2}
                    className="block w-full border-gray-300 rounded-md shadow-sm focus:ring-primary-500 focus:border-primary-500 sm:text-sm"
                  />
                </div>
              </div>
            ) : (
              <dl className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <div>
                  <dt className="text-sm font-medium text-gray-500">Species</dt>
                  <dd className="mt-1 text-sm text-gray-900">{pet.species}</dd>
                </div>
                <div>
                  <dt className="text-sm font-medium text-gray-500">Breed</dt>
                  <dd className="mt-1 text-sm text-gray-900">{pet.breed || 'N/A'}</dd>
                </div>
                <div>
                  <dt className="text-sm font-medium text-gray-500">Color</dt>
                  <dd className="mt-1 text-sm text-gray-900">{pet.color || 'N/A'}</dd>
                </div>
                <div>
                  <dt className="text-sm font-medium text-gray-500">Gender</dt>
                  <dd className="mt-1 text-sm text-gray-900">{pet.gender || 'N/A'}</dd>
                </div>
                <div>
                  <dt className="text-sm font-medium text-gray-500">Weight</dt>
                  <dd className="mt-1 text-sm text-gray-900">{pet.weight_lbs ? `${pet.weight_lbs} lbs` : 'N/A'}</dd>
                </div>
                <div>
                  <dt className="text-sm font-medium text-gray-500">Location</dt>
                  <dd className="mt-1 text-sm text-gray-900">{pet.location || 'N/A'}</dd>
                </div>
                {pet.description && (
                  <div className="sm:col-span-2">
                    <dt className="text-sm font-medium text-gray-500">Description</dt>
                    <dd className="mt-1 text-sm text-gray-900">{pet.description}</dd>
                  </div>
                )}
                {pet.special_needs && (
                  <div className="sm:col-span-2">
                    <dt className="text-sm font-medium text-gray-500">Special Needs</dt>
                    <dd className="mt-1 text-sm text-gray-900">{pet.special_needs}</dd>
                  </div>
                )}
              </dl>
            )}
          </CardBody>
        </Card>

        {/* Applications Referencing This Pet */}
        <Card>
          <CardHeader>
            <h2 className="text-lg font-semibold">
              Applications ({applications?.length || 0})
            </h2>
          </CardHeader>
          <CardBody>
            {applications && applications.length > 0 ? (
              <div className="overflow-x-auto">
                <table className="min-w-full divide-y divide-gray-200">
                  <thead className="bg-gray-50">
                    <tr>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Applicant
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Type
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Reference
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Status
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Submitted
                      </th>
                    </tr>
                  </thead>
                  <tbody className="bg-white divide-y divide-gray-200">
                    {applications.map((app) => {
                      const isFirstChoice = app.applying_for?.toLowerCase().includes(pet.name.toLowerCase())
                      const isSecondChoice = app.second_choice?.toLowerCase().includes(pet.name.toLowerCase())
                      return (
                        <tr key={app.id} className="hover:bg-gray-50">
                          <td className="px-6 py-4 whitespace-nowrap">
                            <Link
                              to={`/applications/${app.id}`}
                              className="text-sm font-medium text-primary-600 hover:text-primary-900"
                            >
                              {app.applicant_name}
                            </Link>
                            <div className="text-sm text-gray-500">{app.applicant_email}</div>
                          </td>
                          <td className="px-6 py-4 whitespace-nowrap">
                            <span className="px-2 inline-flex text-xs leading-5 font-semibold rounded-full bg-gray-100 text-gray-800">
                              {app.application_type}
                            </span>
                          </td>
                          <td className="px-6 py-4 whitespace-nowrap">
                            {isFirstChoice && (
                              <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-blue-100 text-blue-800">
                                First Choice
                              </span>
                            )}
                            {isSecondChoice && (
                              <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-purple-100 text-purple-800 ml-1">
                                Second Choice
                              </span>
                            )}
                          </td>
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
                        </tr>
                      )
                    })}
                  </tbody>
                </table>
              </div>
            ) : (
              <p className="text-sm text-gray-500 text-center py-4">
                No applications reference this pet
              </p>
            )}
          </CardBody>
        </Card>

        {/* Events Calendar */}
        <Card>
          <CardHeader>
            <div className="flex justify-between items-center">
              <h2 className="text-lg font-semibold">Events & Medical</h2>
              {isCoordinator && (
                <Button size="sm" onClick={() => setShowAddEventModal(true)}>
                  Add Event
                </Button>
              )}
            </div>
          </CardHeader>
          <CardBody>
            {pet.events && pet.events.length > 0 ? (
              <div className="space-y-6">
                {Object.entries(groupedEvents).map(([monthYear, events]) => (
                  <div key={monthYear}>
                    <h3 className="text-sm font-semibold text-gray-700 mb-3">{monthYear}</h3>
                    <div className="space-y-3">
                      {events
                        .sort((a, b) => new Date(a.event_date).getTime() - new Date(b.event_date).getTime())
                        .map((event) => (
                          <div
                            key={event.id}
                            className={`border rounded-lg p-4 ${getEventTypeColor(event.event_type)} ${
                              event.is_completed ? 'opacity-60' : ''
                            }`}
                          >
                            <div className="flex justify-between items-start">
                              <div className="flex items-start space-x-3">
                                <input
                                  type="checkbox"
                                  checked={event.is_completed}
                                  onChange={() =>
                                    updateEventMutation.mutate({
                                      eventId: event.id,
                                      data: { is_completed: !event.is_completed },
                                    })
                                  }
                                  disabled={!isCoordinator}
                                  className="mt-1 rounded border-gray-300 text-primary-600 focus:ring-primary-500"
                                />
                                <div>
                                  <h4 className={`font-medium ${event.is_completed ? 'line-through' : ''}`}>
                                    {event.title}
                                  </h4>
                                  <p className="text-sm text-gray-600">{formatDateTime(event.event_date)}</p>
                                  {event.description && (
                                    <p className="text-sm text-gray-500 mt-1">{event.description}</p>
                                  )}
                                  {event.reminder_date && (
                                    <p className="text-xs text-gray-500 mt-1">
                                      Reminder: {formatDateTime(event.reminder_date)}
                                    </p>
                                  )}
                                </div>
                              </div>
                              <div className="flex items-center space-x-2">
                                <span className="text-xs font-medium uppercase">{event.event_type}</span>
                                {isCoordinator && (
                                  <button
                                    onClick={() => {
                                      if (confirm('Delete this event?')) {
                                        deleteEventMutation.mutate(event.id)
                                      }
                                    }}
                                    className="text-gray-400 hover:text-red-500"
                                  >
                                    &times;
                                  </button>
                                )}
                              </div>
                            </div>
                          </div>
                        ))}
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-sm text-gray-500 text-center py-4">No events scheduled</p>
            )}
          </CardBody>
        </Card>
      </div>

      <AddEventModal
        isOpen={showAddEventModal}
        onClose={() => setShowAddEventModal(false)}
        onSubmit={(data) => addEventMutation.mutate(data)}
        isLoading={addEventMutation.isPending}
      />
    </Layout>
  )
}
