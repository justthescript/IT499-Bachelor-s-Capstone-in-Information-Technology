import { useState, useRef } from 'react'
import { Link } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Layout } from '@/components/common/Layout'
import { Card, CardHeader, CardBody } from '@/components/common/Card'
import { Button } from '@/components/common/Button'
import api from '@/lib/api'
import { Pet } from '@/types'
import { useToast } from '@/contexts/ToastContext'
import { useAuth } from '@/contexts/AuthContext'

interface CreatePetModalProps {
  isOpen: boolean
  onClose: () => void
  onSubmit: (data: Partial<Pet>) => void
  isLoading: boolean
}

function CreatePetModal({ isOpen, onClose, onSubmit, isLoading }: CreatePetModalProps) {
  const [name, setName] = useState('')
  const [species, setSpecies] = useState('Dog')
  const [breed, setBreed] = useState('')
  const [gender, setGender] = useState('')
  const [status, setStatus] = useState('Available')
  const [location, setLocation] = useState('')
  const [description, setDescription] = useState('')

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    onSubmit({
      name,
      species,
      breed: breed || undefined,
      gender: gender || undefined,
      status,
      location: location || undefined,
      description: description || undefined,
    })
  }

  const handleClose = () => {
    setName('')
    setSpecies('Dog')
    setBreed('')
    setGender('')
    setStatus('Available')
    setLocation('')
    setDescription('')
    onClose()
  }

  if (!isOpen) return null

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto">
      <div className="flex items-center justify-center min-h-screen px-4 pt-4 pb-20 text-center sm:p-0">
        <div className="fixed inset-0 transition-opacity bg-gray-500 bg-opacity-75" onClick={handleClose} />
        <div className="relative inline-block w-full max-w-lg p-6 my-8 text-left align-middle transition-all transform bg-white shadow-xl rounded-lg">
          <h3 className="text-lg font-medium leading-6 text-gray-900 mb-4">Add New Pet</h3>
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Name *</label>
                <input
                  type="text"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  required
                  className="block w-full border-gray-300 rounded-md shadow-sm focus:ring-primary-500 focus:border-primary-500 sm:text-sm"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Species</label>
                <select
                  value={species}
                  onChange={(e) => setSpecies(e.target.value)}
                  className="block w-full border-gray-300 rounded-md shadow-sm focus:ring-primary-500 focus:border-primary-500 sm:text-sm"
                >
                  <option value="Dog">Dog</option>
                  <option value="Cat">Cat</option>
                  <option value="Other">Other</option>
                </select>
              </div>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Breed</label>
                <input
                  type="text"
                  value={breed}
                  onChange={(e) => setBreed(e.target.value)}
                  className="block w-full border-gray-300 rounded-md shadow-sm focus:ring-primary-500 focus:border-primary-500 sm:text-sm"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Gender</label>
                <select
                  value={gender}
                  onChange={(e) => setGender(e.target.value)}
                  className="block w-full border-gray-300 rounded-md shadow-sm focus:ring-primary-500 focus:border-primary-500 sm:text-sm"
                >
                  <option value="">Select</option>
                  <option value="Male">Male</option>
                  <option value="Female">Female</option>
                </select>
              </div>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Status</label>
                <select
                  value={status}
                  onChange={(e) => setStatus(e.target.value)}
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
                  value={location}
                  onChange={(e) => setLocation(e.target.value)}
                  className="block w-full border-gray-300 rounded-md shadow-sm focus:ring-primary-500 focus:border-primary-500 sm:text-sm"
                />
              </div>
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
                {isLoading ? 'Creating...' : 'Create Pet'}
              </Button>
            </div>
          </form>
        </div>
      </div>
    </div>
  )
}

export function Pets() {
  const queryClient = useQueryClient()
  const toast = useToast()
  const { user } = useAuth()
  const fileInputRef = useRef<HTMLInputElement>(null)

  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState('')
  const [breedFilter, setBreedFilter] = useState('')
  const [locationFilter, setLocationFilter] = useState('')
  const [selectedPets, setSelectedPets] = useState<number[]>([])
  const [showCreateModal, setShowCreateModal] = useState(false)
  const [bulkStatus, setBulkStatus] = useState('')

  const isCoordinator = user?.role === 'Admin' || user?.role === 'Coordinator'

  const { data: pets, isLoading } = useQuery<Pet[]>({
    queryKey: ['pets', search, statusFilter, breedFilter, locationFilter],
    queryFn: async () => {
      const params: Record<string, string> = {}
      if (search) params.search = search
      if (statusFilter) params.status = statusFilter
      if (breedFilter) params.breed = breedFilter
      if (locationFilter) params.location = locationFilter
      const response = await api.get('/pets', { params })
      return response.data
    },
  })

  const { data: statuses } = useQuery<string[]>({
    queryKey: ['pet-statuses'],
    queryFn: async () => {
      const response = await api.get('/pets/statuses')
      return response.data
    },
  })

  const { data: breeds } = useQuery<string[]>({
    queryKey: ['pet-breeds'],
    queryFn: async () => {
      const response = await api.get('/pets/breeds')
      return response.data
    },
  })

  const { data: locations } = useQuery<string[]>({
    queryKey: ['pet-locations'],
    queryFn: async () => {
      const response = await api.get('/pets/locations')
      return response.data
    },
  })

  const createPetMutation = useMutation({
    mutationFn: async (data: Partial<Pet>) => {
      return api.post('/pets', data)
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['pets'] })
      setShowCreateModal(false)
      toast.success('Pet created', 'New pet has been added successfully')
    },
    onError: (error: Error & { response?: { data?: { detail?: string } } }) => {
      toast.error('Failed to create pet', error.response?.data?.detail || 'An error occurred')
    },
  })

  const bulkUpdateMutation = useMutation({
    mutationFn: async (data: { pet_ids: number[]; action: string; status?: string }) => {
      return api.post('/pets/bulk-update', data)
    },
    onSuccess: (_, variables) => {
      queryClient.invalidateQueries({ queryKey: ['pets'] })
      setSelectedPets([])
      setBulkStatus('')
      if (variables.action === 'delete') {
        toast.success('Pets deleted', `${variables.pet_ids.length} pets have been deleted`)
      } else {
        toast.success('Pets updated', `${variables.pet_ids.length} pets have been updated`)
      }
    },
    onError: (error: Error & { response?: { data?: { detail?: string } } }) => {
      toast.error('Bulk operation failed', error.response?.data?.detail || 'An error occurred')
    },
  })

  const importMutation = useMutation({
    mutationFn: async (file: File) => {
      const formData = new FormData()
      formData.append('file', file)
      return api.post('/pets/bulk-import', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
    },
    onSuccess: (response) => {
      queryClient.invalidateQueries({ queryKey: ['pets'] })
      toast.success('Import complete', response.data.message)
      if (response.data.errors?.length > 0) {
        console.error('Import errors:', response.data.errors)
      }
    },
    onError: (error: Error & { response?: { data?: { detail?: string } } }) => {
      toast.error('Import failed', error.response?.data?.detail || 'An error occurred')
    },
  })

  const handleSelectAll = () => {
    if (selectedPets.length === pets?.length) {
      setSelectedPets([])
    } else {
      setSelectedPets(pets?.map((p) => p.id) || [])
    }
  }

  const handleSelectPet = (id: number) => {
    setSelectedPets((prev) => (prev.includes(id) ? prev.filter((p) => p !== id) : [...prev, id]))
  }

  const handleBulkStatusUpdate = () => {
    if (selectedPets.length > 0 && bulkStatus) {
      bulkUpdateMutation.mutate({
        pet_ids: selectedPets,
        action: 'update',
        status: bulkStatus,
      })
    }
  }

  const handleBulkDelete = () => {
    if (selectedPets.length > 0 && confirm(`Delete ${selectedPets.length} pets? This cannot be undone.`)) {
      bulkUpdateMutation.mutate({
        pet_ids: selectedPets,
        action: 'delete',
      })
    }
  }

  const handleExport = async () => {
    const params: Record<string, string> = {}
    if (statusFilter) params.status = statusFilter

    const response = await api.get('/pets/export', {
      params,
      responseType: 'blob',
    })

    const url = window.URL.createObjectURL(new Blob([response.data]))
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', 'pets_export.csv')
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)
    toast.success('Export complete', 'Pets have been exported to CSV')
  }

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (file) {
      importMutation.mutate(file)
    }
    if (fileInputRef.current) {
      fileInputRef.current.value = ''
    }
  }

  const getStatusColor = (status: string) => {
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

  return (
    <Layout>
      <div className="space-y-6">
        <div className="flex justify-between items-center">
          <h1 className="text-3xl font-bold text-gray-900">Pets</h1>
          {isCoordinator && (
            <div className="flex space-x-2">
              <input
                type="file"
                accept=".csv"
                ref={fileInputRef}
                onChange={handleFileChange}
                className="hidden"
              />
              <Button variant="secondary" onClick={() => fileInputRef.current?.click()}>
                Import CSV
              </Button>
              <Button variant="secondary" onClick={handleExport}>
                Export CSV
              </Button>
              <Button onClick={() => setShowCreateModal(true)}>Add Pet</Button>
            </div>
          )}
        </div>

        {/* Filters */}
        <Card>
          <CardBody>
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Search</label>
                <input
                  type="text"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder="Search by name, breed..."
                  className="block w-full border-gray-300 rounded-md shadow-sm focus:ring-primary-500 focus:border-primary-500 sm:text-sm"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Status</label>
                <select
                  value={statusFilter}
                  onChange={(e) => setStatusFilter(e.target.value)}
                  className="block w-full border-gray-300 rounded-md shadow-sm focus:ring-primary-500 focus:border-primary-500 sm:text-sm"
                >
                  <option value="">All Statuses</option>
                  {statuses?.map((s) => (
                    <option key={s} value={s}>
                      {s}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Breed</label>
                <select
                  value={breedFilter}
                  onChange={(e) => setBreedFilter(e.target.value)}
                  className="block w-full border-gray-300 rounded-md shadow-sm focus:ring-primary-500 focus:border-primary-500 sm:text-sm"
                >
                  <option value="">All Breeds</option>
                  {breeds?.map((b) => (
                    <option key={b} value={b}>
                      {b}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Location</label>
                <select
                  value={locationFilter}
                  onChange={(e) => setLocationFilter(e.target.value)}
                  className="block w-full border-gray-300 rounded-md shadow-sm focus:ring-primary-500 focus:border-primary-500 sm:text-sm"
                >
                  <option value="">All Locations</option>
                  {locations?.map((l) => (
                    <option key={l} value={l}>
                      {l}
                    </option>
                  ))}
                </select>
              </div>
            </div>
          </CardBody>
        </Card>

        {/* Bulk Actions */}
        {isCoordinator && selectedPets.length > 0 && (
          <Card>
            <CardBody>
              <div className="flex items-center space-x-4">
                <span className="text-sm font-medium text-gray-700">
                  {selectedPets.length} pet(s) selected
                </span>
                <select
                  value={bulkStatus}
                  onChange={(e) => setBulkStatus(e.target.value)}
                  className="border-gray-300 rounded-md shadow-sm focus:ring-primary-500 focus:border-primary-500 sm:text-sm"
                >
                  <option value="">Change Status...</option>
                  <option value="Available">Available</option>
                  <option value="Adopted">Adopted</option>
                  <option value="Fostered">Fostered</option>
                  <option value="On Hold">On Hold</option>
                  <option value="Medical Hold">Medical Hold</option>
                </select>
                <Button size="sm" onClick={handleBulkStatusUpdate} disabled={!bulkStatus}>
                  Update Status
                </Button>
                <Button size="sm" variant="danger" onClick={handleBulkDelete}>
                  Delete
                </Button>
                <Button size="sm" variant="secondary" onClick={() => setSelectedPets([])}>
                  Clear Selection
                </Button>
              </div>
            </CardBody>
          </Card>
        )}

        {/* Pets Table */}
        <Card>
          <CardHeader>
            <h2 className="text-lg font-semibold">
              {pets?.length || 0} Pet{pets?.length !== 1 ? 's' : ''}
            </h2>
          </CardHeader>
          <CardBody>
            {isLoading ? (
              <div className="text-center py-8">Loading pets...</div>
            ) : pets && pets.length > 0 ? (
              <div className="overflow-x-auto">
                <table className="min-w-full divide-y divide-gray-200">
                  <thead className="bg-gray-50">
                    <tr>
                      {isCoordinator && (
                        <th className="px-4 py-3 text-left">
                          <input
                            type="checkbox"
                            checked={selectedPets.length === pets.length}
                            onChange={handleSelectAll}
                            className="rounded border-gray-300 text-primary-600 focus:ring-primary-500"
                          />
                        </th>
                      )}
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Name
                      </th>
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Species
                      </th>
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Breed
                      </th>
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Gender
                      </th>
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Status
                      </th>
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Location
                      </th>
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        Actions
                      </th>
                    </tr>
                  </thead>
                  <tbody className="bg-white divide-y divide-gray-200">
                    {pets.map((pet) => (
                      <tr key={pet.id} className="hover:bg-gray-50">
                        {isCoordinator && (
                          <td className="px-4 py-4">
                            <input
                              type="checkbox"
                              checked={selectedPets.includes(pet.id)}
                              onChange={() => handleSelectPet(pet.id)}
                              className="rounded border-gray-300 text-primary-600 focus:ring-primary-500"
                            />
                          </td>
                        )}
                        <td className="px-4 py-4 whitespace-nowrap">
                          <div className="flex items-center">
                            {pet.images && pet.images.length > 0 ? (
                              <img
                                src={pet.images[0]}
                                alt={pet.name}
                                className="h-10 w-10 rounded-full object-cover mr-3"
                              />
                            ) : (
                              <div className="h-10 w-10 rounded-full bg-gray-200 flex items-center justify-center mr-3">
                                <span className="text-gray-500 text-sm">{pet.name[0]}</span>
                              </div>
                            )}
                            <Link
                              to={`/pets/${pet.id}`}
                              className="text-sm font-medium text-primary-600 hover:text-primary-900"
                            >
                              {pet.name}
                            </Link>
                          </div>
                        </td>
                        <td className="px-4 py-4 whitespace-nowrap text-sm text-gray-500">
                          {pet.species}
                        </td>
                        <td className="px-4 py-4 whitespace-nowrap text-sm text-gray-500">
                          {pet.breed || '-'}
                        </td>
                        <td className="px-4 py-4 whitespace-nowrap text-sm text-gray-500">
                          {pet.gender || '-'}
                        </td>
                        <td className="px-4 py-4 whitespace-nowrap">
                          <span
                            className={`px-2 py-1 text-xs font-semibold rounded-full ${getStatusColor(
                              pet.status
                            )}`}
                          >
                            {pet.status}
                          </span>
                        </td>
                        <td className="px-4 py-4 whitespace-nowrap text-sm text-gray-500">
                          {pet.location || '-'}
                        </td>
                        <td className="px-4 py-4 whitespace-nowrap">
                          <Link to={`/pets/${pet.id}`}>
                            <Button size="sm" variant="secondary">
                              View
                            </Button>
                          </Link>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p className="text-sm text-gray-500 text-center py-8">No pets found</p>
            )}
          </CardBody>
        </Card>
      </div>

      <CreatePetModal
        isOpen={showCreateModal}
        onClose={() => setShowCreateModal(false)}
        onSubmit={(data) => createPetMutation.mutate(data)}
        isLoading={createPetMutation.isPending}
      />
    </Layout>
  )
}
