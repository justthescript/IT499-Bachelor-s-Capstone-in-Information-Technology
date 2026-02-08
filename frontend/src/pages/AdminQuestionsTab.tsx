import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Card, CardHeader, CardBody } from '@/components/common/Card'
import { Button } from '@/components/common/Button'
import api from '@/lib/api'
import { FosterProfileQuestion, QuestionType } from '@/types'
import { useToast } from '@/contexts/ToastContext'
import { Trash2, Edit, Plus, MoveUp, MoveDown } from 'lucide-react'

interface QuestionModalProps {
  isOpen: boolean
  onClose: () => void
  question: FosterProfileQuestion | null
}

function QuestionModal({ isOpen, onClose, question }: QuestionModalProps) {
  const [questionText, setQuestionText] = useState(question?.question_text || '')
  const [questionType, setQuestionType] = useState<QuestionType>(question?.question_type || 'text')
  const [isRequired, setIsRequired] = useState(question?.is_required ?? true)
  const [isActive, setIsActive] = useState(question?.is_active ?? true)
  const [helperText, setHelperText] = useState(question?.helper_text || '')
  const [options, setOptions] = useState<string>(question?.options?.join('\n') || '')
  const [minValue, setMinValue] = useState<string>(question?.min_value?.toString() || '')
  const [maxValue, setMaxValue] = useState<string>(question?.max_value?.toString() || '')

  const queryClient = useQueryClient()
  const toast = useToast()

  const createMutation = useMutation({
    mutationFn: async (data: any) => {
      return api.post('/foster-profile-questions', data)
    },
    onSuccess: () => {
      toast.success('Question created', 'Successfully created new question')
      queryClient.invalidateQueries({ queryKey: ['foster-profile-questions'] })
      handleClose()
    },
    onError: () => {
      toast.error('Error', 'Failed to create question')
    },
  })

  const updateMutation = useMutation({
    mutationFn: async (data: any) => {
      return api.patch(`/foster-profile-questions/${question?.id}`, data)
    },
    onSuccess: () => {
      toast.success('Question updated', 'Successfully updated question')
      queryClient.invalidateQueries({ queryKey: ['foster-profile-questions'] })
      handleClose()
    },
    onError: () => {
      toast.error('Error', 'Failed to update question')
    },
  })

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()

    const data: any = {
      question_text: questionText,
      question_type: questionType,
      is_required: isRequired,
      is_active: isActive,
      helper_text: helperText || null,
    }

    // Add options for dropdown, radio, checkbox
    if (['dropdown', 'radio', 'checkbox'].includes(questionType)) {
      data.options = options
        .split('\n')
        .map((o) => o.trim())
        .filter((o) => o.length > 0)
    } else {
      data.options = null
    }

    // Add min/max for number type
    if (questionType === 'number') {
      data.min_value = minValue ? parseInt(minValue) : null
      data.max_value = maxValue ? parseInt(maxValue) : null
    } else {
      data.min_value = null
      data.max_value = null
    }

    if (question) {
      updateMutation.mutate(data)
    } else {
      createMutation.mutate(data)
    }
  }

  const handleClose = () => {
    setQuestionText('')
    setQuestionType('text')
    setIsRequired(true)
    setIsActive(true)
    setHelperText('')
    setOptions('')
    setMinValue('')
    setMaxValue('')
    onClose()
  }

  if (!isOpen) return null

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto">
      <div className="flex items-center justify-center min-h-screen px-4 pt-4 pb-20 text-center sm:p-0">
        <div className="fixed inset-0 transition-opacity bg-gray-500 bg-opacity-75" onClick={handleClose} />

        <div className="relative inline-block w-full max-w-2xl px-4 pt-5 pb-4 overflow-hidden text-left align-bottom transition-all transform bg-white rounded-lg shadow-xl sm:my-8 sm:align-middle sm:p-6">
          <div className="absolute top-0 right-0 pt-4 pr-4">
            <button
              type="button"
              onClick={handleClose}
              className="text-gray-400 hover:text-gray-500"
            >
              <span className="sr-only">Close</span>
              <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>

          <form onSubmit={handleSubmit}>
            <div className="mb-6">
              <h3 className="text-lg font-medium text-gray-900">
                {question ? 'Edit Question' : 'Add New Question'}
              </h3>
            </div>

            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700">Question Text *</label>
                <textarea
                  value={questionText}
                  onChange={(e) => setQuestionText(e.target.value)}
                  required
                  rows={3}
                  className="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-primary-500 focus:border-primary-500"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700">Question Type *</label>
                <select
                  value={questionType}
                  onChange={(e) => setQuestionType(e.target.value as QuestionType)}
                  required
                  className="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-primary-500 focus:border-primary-500"
                >
                  <option value="text">Free Text</option>
                  <option value="number">Number Only</option>
                  <option value="dropdown">Dropdown</option>
                  <option value="radio">Radio Button</option>
                  <option value="checkbox">Checkboxes</option>
                </select>
              </div>

              {['dropdown', 'radio', 'checkbox'].includes(questionType) && (
                <div>
                  <label className="block text-sm font-medium text-gray-700">
                    Options (one per line) *
                  </label>
                  <textarea
                    value={options}
                    onChange={(e) => setOptions(e.target.value)}
                    required
                    rows={5}
                    placeholder="Option 1&#10;Option 2&#10;Option 3"
                    className="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-primary-500 focus:border-primary-500 font-mono text-sm"
                  />
                </div>
              )}

              {questionType === 'number' && (
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block text-sm font-medium text-gray-700">Min Value</label>
                    <input
                      type="number"
                      value={minValue}
                      onChange={(e) => setMinValue(e.target.value)}
                      className="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-primary-500 focus:border-primary-500"
                    />
                  </div>
                  <div>
                    <label className="block text-sm font-medium text-gray-700">Max Value</label>
                    <input
                      type="number"
                      value={maxValue}
                      onChange={(e) => setMaxValue(e.target.value)}
                      className="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-primary-500 focus:border-primary-500"
                    />
                  </div>
                </div>
              )}

              <div>
                <label className="block text-sm font-medium text-gray-700">Helper Text</label>
                <input
                  type="text"
                  value={helperText}
                  onChange={(e) => setHelperText(e.target.value)}
                  placeholder="Optional hint or description"
                  className="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-primary-500 focus:border-primary-500"
                />
              </div>

              <div className="flex items-center space-x-6">
                <label className="flex items-center">
                  <input
                    type="checkbox"
                    checked={isRequired}
                    onChange={(e) => setIsRequired(e.target.checked)}
                    className="h-4 w-4 text-primary-600 focus:ring-primary-500 border-gray-300 rounded"
                  />
                  <span className="ml-2 text-sm text-gray-700">Required</span>
                </label>

                <label className="flex items-center">
                  <input
                    type="checkbox"
                    checked={isActive}
                    onChange={(e) => setIsActive(e.target.checked)}
                    className="h-4 w-4 text-primary-600 focus:ring-primary-500 border-gray-300 rounded"
                  />
                  <span className="ml-2 text-sm text-gray-700">Active</span>
                </label>
              </div>
            </div>

            <div className="mt-6 flex justify-end space-x-3">
              <Button type="button" variant="secondary" onClick={handleClose}>
                Cancel
              </Button>
              <Button
                type="submit"
                isLoading={createMutation.isPending || updateMutation.isPending}
              >
                {question ? 'Update' : 'Create'}
              </Button>
            </div>
          </form>
        </div>
      </div>
    </div>
  )
}

export function AdminQuestionsTab() {
  const [showQuestionModal, setShowQuestionModal] = useState(false)
  const [editingQuestion, setEditingQuestion] = useState<FosterProfileQuestion | null>(null)

  const queryClient = useQueryClient()
  const toast = useToast()

  const { data: questions, isLoading } = useQuery<FosterProfileQuestion[]>({
    queryKey: ['foster-profile-questions'],
    queryFn: async () => {
      const response = await api.get('/foster-profile-questions?active_only=false')
      return response.data
    },
  })

  const deleteMutation = useMutation({
    mutationFn: async (id: number) => {
      return api.delete(`/foster-profile-questions/${id}`)
    },
    onSuccess: () => {
      toast.success('Question deleted', 'Successfully deleted question')
      queryClient.invalidateQueries({ queryKey: ['foster-profile-questions'] })
    },
    onError: () => {
      toast.error('Error', 'Failed to delete question')
    },
  })

  const updateOrderMutation = useMutation({
    mutationFn: async ({ id, order }: { id: number; order: number }) => {
      return api.patch(`/foster-profile-questions/${id}`, { order })
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['foster-profile-questions'] })
    },
  })

  const handleEdit = (question: FosterProfileQuestion) => {
    setEditingQuestion(question)
    setShowQuestionModal(true)
  }

  const handleAdd = () => {
    setEditingQuestion(null)
    setShowQuestionModal(true)
  }

  const handleMoveUp = (question: FosterProfileQuestion, index: number) => {
    if (index === 0) return
    const prevQuestion = questions![index - 1]
    updateOrderMutation.mutate({ id: question.id, order: prevQuestion.order })
    updateOrderMutation.mutate({ id: prevQuestion.id, order: question.order })
  }

  const handleMoveDown = (question: FosterProfileQuestion, index: number) => {
    if (!questions || index === questions.length - 1) return
    const nextQuestion = questions[index + 1]
    updateOrderMutation.mutate({ id: question.id, order: nextQuestion.order })
    updateOrderMutation.mutate({ id: nextQuestion.id, order: question.order })
  }

  const getQuestionTypeLabel = (type: QuestionType): string => {
    const labels: Record<QuestionType, string> = {
      text: 'Free Text',
      number: 'Number',
      dropdown: 'Dropdown',
      radio: 'Radio Button',
      checkbox: 'Checkboxes',
    }
    return labels[type]
  }

  return (
    <>
      <Card>
        <CardHeader>
          <div className="flex justify-between items-center">
            <h2 className="text-lg font-semibold">Foster Profile Questions</h2>
            <Button size="sm" onClick={handleAdd}>
              <Plus className="w-4 h-4 mr-1" />
              Add Question
            </Button>
          </div>
        </CardHeader>
        <CardBody>
          {isLoading ? (
            <p className="text-gray-500">Loading questions...</p>
          ) : !questions || questions.length === 0 ? (
            <p className="text-gray-500">No questions yet. Add one to get started!</p>
          ) : (
            <div className="space-y-3">
              {questions.map((question, index) => (
                <div
                  key={question.id}
                  className={`border rounded-lg p-4 ${
                    question.is_active ? 'bg-white' : 'bg-gray-50'
                  }`}
                >
                  <div className="flex justify-between items-start">
                    <div className="flex-1">
                      <div className="flex items-center gap-2 mb-2">
                        <span className="text-sm font-medium text-gray-500">#{question.order}</span>
                        <span
                          className={`text-xs px-2 py-1 rounded ${
                            question.is_active
                              ? 'bg-green-100 text-green-800'
                              : 'bg-gray-100 text-gray-800'
                          }`}
                        >
                          {question.is_active ? 'Active' : 'Inactive'}
                        </span>
                        <span className="text-xs px-2 py-1 rounded bg-blue-100 text-blue-800">
                          {getQuestionTypeLabel(question.question_type)}
                        </span>
                        {question.is_required && (
                          <span className="text-xs px-2 py-1 rounded bg-red-100 text-red-800">
                            Required
                          </span>
                        )}
                      </div>
                      <p className="text-sm font-medium text-gray-900 mb-1">
                        {question.question_text}
                      </p>
                      {question.helper_text && (
                        <p className="text-xs text-gray-500 mb-2">{question.helper_text}</p>
                      )}
                      {question.options && question.options.length > 0 && (
                        <div className="text-xs text-gray-600 mt-2">
                          <span className="font-medium">Options:</span> {question.options.join(', ')}
                        </div>
                      )}
                      {question.question_type === 'number' && (question.min_value !== null || question.max_value !== null) && (
                        <div className="text-xs text-gray-600 mt-2">
                          <span className="font-medium">Range:</span>{' '}
                          {question.min_value ?? '∞'} - {question.max_value ?? '∞'}
                        </div>
                      )}
                    </div>
                    <div className="flex items-center gap-1 ml-4">
                      <button
                        onClick={() => handleMoveUp(question, index)}
                        disabled={index === 0}
                        className="p-1 text-gray-400 hover:text-gray-600 disabled:opacity-30"
                      >
                        <MoveUp className="w-4 h-4" />
                      </button>
                      <button
                        onClick={() => handleMoveDown(question, index)}
                        disabled={index === questions.length - 1}
                        className="p-1 text-gray-400 hover:text-gray-600 disabled:opacity-30"
                      >
                        <MoveDown className="w-4 h-4" />
                      </button>
                      <button
                        onClick={() => handleEdit(question)}
                        className="p-1 text-blue-600 hover:text-blue-800"
                      >
                        <Edit className="w-4 h-4" />
                      </button>
                      <button
                        onClick={() => {
                          if (window.confirm('Are you sure you want to delete this question?')) {
                            deleteMutation.mutate(question.id)
                          }
                        }}
                        className="p-1 text-red-600 hover:text-red-800"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardBody>
      </Card>

      <QuestionModal
        isOpen={showQuestionModal}
        onClose={() => {
          setShowQuestionModal(false)
          setEditingQuestion(null)
        }}
        question={editingQuestion}
      />
    </>
  )
}
