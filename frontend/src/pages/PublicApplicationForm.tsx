import { useState } from 'react'
import { useQuery, useMutation } from '@tanstack/react-query'
import { Button } from '@/components/common/Button'
import api from '@/lib/api'
import { ApplicationQuestion, ApplicationType } from '@/types'

interface PublicApplicationFormProps {
  applicationType: ApplicationType
  title: string
}

export function PublicApplicationForm({ applicationType, title }: PublicApplicationFormProps) {
  const [formData, setFormData] = useState<Record<number, any>>({})
  const [applicantName, setApplicantName] = useState('')
  const [applicantEmail, setApplicantEmail] = useState('')
  const [applicantPhone, setApplicantPhone] = useState('')
  const [submitted, setSubmitted] = useState(false)

  const { data: questions, isLoading } = useQuery<ApplicationQuestion[]>({
    queryKey: ['public-application-questions', applicationType],
    queryFn: async () => {
      const response = await api.get(`/application-questions?application_type=${applicationType}&active_only=true`)
      return response.data
    },
  })

  const submitMutation = useMutation({
    mutationFn: async (data: any) => {
      return api.post('/public/submit-application', data)
    },
    onSuccess: () => {
      setSubmitted(true)
      window.scrollTo(0, 0)
    },
    onError: (error: any) => {
      alert(error.response?.data?.detail || 'Failed to submit application. Please try again.')
    },
  })

  const handleInputChange = (questionId: number, value: any) => {
    setFormData(prev => ({
      ...prev,
      [questionId]: value
    }))
  }

  const handleCheckboxChange = (questionId: number, option: string, checked: boolean) => {
    const currentValues = formData[questionId] || []
    if (checked) {
      handleInputChange(questionId, [...currentValues, option])
    } else {
      handleInputChange(questionId, currentValues.filter((v: string) => v !== option))
    }
  }

  // Determine if a question should be visible based on conditional logic
  const shouldShowQuestion = (question: ApplicationQuestion): boolean => {
    if (!question.helper_text) {
      return true // No conditions, always show
    }

    const helperLower = question.helper_text.toLowerCase()

    // Co-Foster conditional: "Required if you have a Co-Foster"
    if (helperLower.includes('required if you have a co-foster')) {
      const coFosterQuestion = questions?.find(q => q.question_text === 'Do you have a Co-Foster?')
      if (coFosterQuestion) {
        return formData[coFosterQuestion.id] === 'Yes'
      }
    }

    // Pets conditional: "Required if you have pets"
    if (helperLower.includes('required if you have pets')) {
      const petsQuestion = questions?.find(q => q.question_text === 'Do you currently have any pets?')
      if (petsQuestion) {
        return formData[petsQuestion.id] === 'Yes'
      }
    }

    // Not altered conditional: "Required if pets are not altered"
    if (helperLower.includes('required if pets are not altered') || helperLower.includes('please explain why')) {
      const alteredQuestion = questions?.find(q => q.question_text === 'Are your current pets altered?')
      if (alteredQuestion) {
        return formData[alteredQuestion.id] === 'No'
      }
    }

    // Rent conditional: "Required if you rent"
    if (helperLower.includes('required if you rent')) {
      const rentOwnQuestion = questions?.find(q => q.question_text === 'Do you rent or own this property?')
      if (rentOwnQuestion) {
        return formData[rentOwnQuestion.id] === 'Rent'
      }
    }

    // Yard conditional: "Required if you have a yard"
    if (helperLower.includes('required if you have a yard')) {
      const yardQuestion = questions?.find(q => q.question_text === 'Do you have a yard?')
      if (yardQuestion) {
        return formData[yardQuestion.id] === 'Yes'
      }
    }

    return true // Default to visible if no conditions matched
  }

  // Filter questions to only show visible ones
  const visibleQuestions = questions?.filter(shouldShowQuestion) || []

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()

    // Validate applicant info
    if (!applicantName || !applicantEmail) {
      alert('Please provide your name and email address.')
      return
    }

    // Validate required fields (only for visible questions)
    const missingFields: string[] = []
    visibleQuestions.forEach(q => {
      if (q.is_required && !formData[q.id]) {
        missingFields.push(q.question_text)
      }
    })

    if (missingFields.length > 0) {
      alert(`Please fill in all required fields:\n${missingFields.join('\n')}`)
      return
    }

    // Format data for submission (include all questions, even hidden ones)
    const answers = questions?.map(q => ({
      question_id: q.id,
      question_text: q.question_text,
      answer: formData[q.id] || null
    }))

    submitMutation.mutate({
      application_type: applicationType,
      applicant_name: applicantName,
      applicant_email: applicantEmail,
      applicant_phone: applicantPhone || null,
      answers
    })
  }

  const renderQuestion = (question: ApplicationQuestion) => {
    const value = formData[question.id]

    switch (question.question_type) {
      case 'text':
        return (
          <textarea
            value={value || ''}
            onChange={(e) => handleInputChange(question.id, e.target.value)}
            rows={3}
            className="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-primary-500 focus:border-primary-500"
          />
        )

      case 'number':
        return (
          <input
            type="number"
            value={value || ''}
            onChange={(e) => handleInputChange(question.id, parseInt(e.target.value))}
            min={question.min_value || undefined}
            max={question.max_value || undefined}
            className="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-primary-500 focus:border-primary-500"
          />
        )

      case 'dropdown':
        return (
          <select
            value={value || ''}
            onChange={(e) => handleInputChange(question.id, e.target.value)}
            className="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-primary-500 focus:border-primary-500"
          >
            <option value="">Select an option...</option>
            {question.options?.map((option) => (
              <option key={option} value={option}>
                {option}
              </option>
            ))}
          </select>
        )

      case 'radio':
        return (
          <div className="mt-2 space-y-2">
            {question.options?.map((option) => (
              <label key={option} className="flex items-center">
                <input
                  type="radio"
                  name={`question-${question.id}`}
                  value={option}
                  checked={value === option}
                  onChange={(e) => handleInputChange(question.id, e.target.value)}
                  className="h-4 w-4 text-primary-600 focus:ring-primary-500 border-gray-300"
                />
                <span className="ml-2 text-sm text-gray-700">{option}</span>
              </label>
            ))}
          </div>
        )

      case 'checkbox':
        return (
          <div className="mt-2 space-y-2">
            {question.options?.map((option) => (
              <label key={option} className="flex items-center">
                <input
                  type="checkbox"
                  checked={(value || []).includes(option)}
                  onChange={(e) => handleCheckboxChange(question.id, option, e.target.checked)}
                  className="h-4 w-4 text-primary-600 focus:ring-primary-500 border-gray-300 rounded"
                />
                <span className="ml-2 text-sm text-gray-700">{option}</span>
              </label>
            ))}
          </div>
        )

      default:
        return null
    }
  }

  if (submitted) {
    return (
      <div className="min-h-screen bg-gray-50 py-12 px-4 sm:px-6 lg:px-8">
        <div className="max-w-2xl mx-auto">
          <div className="bg-white rounded-lg shadow-md p-8 text-center">
            <div className="mx-auto flex items-center justify-center h-12 w-12 rounded-full bg-green-100 mb-4">
              <svg className="h-6 w-6 text-green-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
              </svg>
            </div>
            <h2 className="text-2xl font-bold text-gray-900 mb-2">Application Submitted!</h2>
            <p className="text-gray-600 mb-6">
              Thank you for your {title.toLowerCase()}. We've received your submission and will review it shortly.
            </p>
            <p className="text-sm text-gray-500">
              You should receive a confirmation email at the address you provided.
            </p>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gray-50 py-12 px-4 sm:px-6 lg:px-8">
      <div className="max-w-2xl mx-auto">
        <div className="bg-white rounded-lg shadow-md p-8">
          <h1 className="text-3xl font-bold text-gray-900 mb-2">{title}</h1>
          <p className="text-gray-600 mb-8">
            Please fill out all required fields marked with an asterisk (*).
          </p>

          {isLoading ? (
            <div className="text-center py-12">
              <div className="inline-block animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600"></div>
              <p className="mt-4 text-gray-500">Loading form...</p>
            </div>
          ) : !questions || questions.length === 0 ? (
            <div className="text-center py-12">
              <p className="text-gray-500">No questions available for this application.</p>
            </div>
          ) : (
            <form onSubmit={handleSubmit} className="space-y-6">
              {/* Applicant Information Section */}
              <div className="pb-6 border-b border-gray-200">
                <h2 className="text-xl font-semibold text-gray-900 mb-4">Your Information</h2>

                <div className="space-y-4">
                  <div>
                    <label className="block text-sm font-medium text-gray-700">
                      Full Name <span className="text-red-500">*</span>
                    </label>
                    <input
                      type="text"
                      value={applicantName}
                      onChange={(e) => setApplicantName(e.target.value)}
                      required
                      className="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-primary-500 focus:border-primary-500"
                    />
                  </div>

                  <div>
                    <label className="block text-sm font-medium text-gray-700">
                      Email Address <span className="text-red-500">*</span>
                    </label>
                    <input
                      type="email"
                      value={applicantEmail}
                      onChange={(e) => setApplicantEmail(e.target.value)}
                      required
                      className="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-primary-500 focus:border-primary-500"
                    />
                  </div>

                  <div>
                    <label className="block text-sm font-medium text-gray-700">
                      Phone Number
                    </label>
                    <input
                      type="tel"
                      value={applicantPhone}
                      onChange={(e) => setApplicantPhone(e.target.value)}
                      className="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-primary-500 focus:border-primary-500"
                    />
                  </div>
                </div>
              </div>

              {/* Application Questions Section */}
              <div>
                <h2 className="text-xl font-semibold text-gray-900 mb-4">Application Questions</h2>
                <div className="space-y-6">
                  {visibleQuestions.map((question) => (
                <div key={question.id}>
                  <label className="block text-sm font-medium text-gray-700">
                    {question.question_text}
                    {question.is_required && <span className="text-red-500 ml-1">*</span>}
                  </label>
                  {question.helper_text && (
                    <p className="mt-1 text-xs text-gray-500">{question.helper_text}</p>
                  )}
                  {renderQuestion(question)}
                </div>
                  ))}
                </div>
              </div>

              <div className="pt-6 border-t border-gray-200">
                <Button
                  type="submit"
                  className="w-full"
                  isLoading={submitMutation.isPending}
                >
                  Submit Application
                </Button>
              </div>
            </form>
          )}
        </div>

        <div className="mt-6 text-center text-sm text-gray-500">
          <p>
            Questions? Contact us at{' '}
            <a href="mailto:info@rescuesync.org" className="text-primary-600 hover:text-primary-700">
              info@rescuesync.org
            </a>
          </p>
        </div>
      </div>
    </div>
  )
}
