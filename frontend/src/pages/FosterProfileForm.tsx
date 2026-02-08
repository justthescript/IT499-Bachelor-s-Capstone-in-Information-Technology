import { useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { useQuery, useMutation } from '@tanstack/react-query'
import { Button } from '@/components/common/Button'
import { Card, CardHeader, CardBody } from '@/components/common/Card'
import axios from 'axios'

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1'

export function FosterProfileForm() {
  const { token } = useParams<{ token: string }>()
  const navigate = useNavigate()
  const [capacityMax, setCapacityMax] = useState(1)
  const [importantNotes, setImportantNotes] = useState('')
  const preferences = {}

  const { data: foster, isLoading, error } = useQuery({
    queryKey: ['foster-form', token],
    queryFn: async () => {
      const response = await axios.get(`${API_BASE_URL}/public/foster-form/${token}`)
      return response.data
    },
  })

  const submitMutation = useMutation({
    mutationFn: async (data: { capacity_max: number; important_notes?: string; preferences?: any }) => {
      return axios.post(`${API_BASE_URL}/public/foster-form/${token}`, data)
    },
    onSuccess: () => {
      alert('Profile submitted successfully! Thank you.')
      navigate('/')
    },
    onError: () => {
      alert('Failed to submit profile. Please try again.')
    },
  })

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    submitMutation.mutate({
      capacity_max: capacityMax,
      important_notes: importantNotes,
      preferences,
    })
  }

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <div className="text-gray-500">Loading...</div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <div className="text-red-600">Invalid or expired form link.</div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gray-50 py-12 px-4 sm:px-6 lg:px-8">
      <div className="max-w-2xl mx-auto">
        <div className="text-center mb-8">
          <h1 className="text-3xl font-bold text-primary-600">RescueSync</h1>
          <h2 className="mt-2 text-2xl font-bold text-gray-900">Foster Profile Form</h2>
          <p className="mt-2 text-sm text-gray-600">
            Welcome, {foster?.name}! Please complete your foster profile.
          </p>
        </div>

        <Card>
          <CardHeader>
            <h3 className="text-lg font-semibold">Your Information</h3>
          </CardHeader>
          <CardBody>
            <form onSubmit={handleSubmit} className="space-y-6">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Maximum Capacity
                </label>
                <p className="text-sm text-gray-500 mb-2">
                  How many pets can you foster at once?
                </p>
                <input
                  type="number"
                  min="1"
                  max="10"
                  value={capacityMax}
                  onChange={(e) => setCapacityMax(Number(e.target.value))}
                  className="block w-full border-gray-300 rounded-md shadow-sm focus:ring-primary-500 focus:border-primary-500 sm:text-sm"
                  required
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Important Notes
                </label>
                <p className="text-sm text-gray-500 mb-2">
                  Any important information we should know (allergies, restrictions, etc.)
                </p>
                <textarea
                  value={importantNotes}
                  onChange={(e) => setImportantNotes(e.target.value)}
                  rows={4}
                  className="block w-full border-gray-300 rounded-md shadow-sm focus:ring-primary-500 focus:border-primary-500 sm:text-sm"
                  placeholder="Optional"
                />
              </div>

              <div className="pt-4">
                <Button type="submit" className="w-full" disabled={submitMutation.isPending}>
                  {submitMutation.isPending ? 'Submitting...' : 'Submit Profile'}
                </Button>
              </div>
            </form>
          </CardBody>
        </Card>
      </div>
    </div>
  )
}
