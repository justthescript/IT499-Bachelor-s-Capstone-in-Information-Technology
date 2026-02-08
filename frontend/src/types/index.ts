export interface User {
  id: number
  email: string
  full_name: string
  phone?: string
  role: 'Admin' | 'Coordinator' | 'Volunteer' | 'Foster'
  role_id?: number
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface Permission {
  id: number
  name: string
  code: string
  description?: string
  category: string
  created_at: string
}

export interface Role {
  id: number
  name: string
  description?: string
  is_system_role: boolean
  created_at: string
  updated_at: string
  permissions: Permission[]
}

export interface RoleList {
  id: number
  name: string
  description?: string
  is_system_role: boolean
  permission_count: number
}

export interface ApplicationStatus {
  id: number
  name: string
  order: number
  is_closed: boolean
  color: string
  created_at: string
  updated_at: string
}

export interface CustomQuestion {
  order?: number
  question?: string
  answer_json?: any
}

export interface Application {
  id: number
  pawlytics_id: string
  applicant_name: string
  applicant_email: string
  applicant_phone?: string
  application_type: string
  submitted_at: string
  applying_for?: string  // Pet name they're applying for
  second_choice?: string  // Second choice pet from Q3
  custom_questions?: CustomQuestion[]  // Application Q&A
  pawlytics_payload: Record<string, unknown>
  custom_status_id?: number
  assigned_user_id?: number
  internal_summary?: string
  internal_notes?: string
  scorecard_vet_check: boolean
  scorecard_reference_1: boolean
  scorecard_reference_2: boolean
  scorecard_virtual_home_visit: boolean
  created_at: string
  updated_at: string
  custom_status?: ApplicationStatus
  assigned_user?: User
}

export type TaskStatus = 'Not Started' | 'In Progress' | 'Blocked' | 'Completed'
export type TaskPriority = 'Low' | 'Medium' | 'High' | 'Urgent'

export interface Task {
  id: number
  application_id?: number
  pet_id?: number
  title: string
  description?: string
  owner_user_id?: number
  due_date?: string
  status: TaskStatus
  priority: TaskPriority
  is_archived: boolean
  created_at: string
  completed_at?: string
}

export interface TaskTemplate {
  id: number
  name: string
  trigger_status_id: number
  task_title: string
  task_description?: string
  days_until_due?: number
  created_at: string
}

export interface Foster {
  id: number
  application_id?: number
  name: string
  email: string
  phone?: string
  foster_status: 'Pending' | 'Active' | 'Vacation' | 'Retired'
  capacity_max: number
  preferences?: Record<string, unknown>
  important_notes?: string
  last_profile_update?: string
  availability: 'Unavailable' | 'Empty Foster' | 'Available Foster' | 'At Capacity'
  created_at: string
  updated_at: string
}

export interface Assignment {
  id: number
  foster_id: number
  pet_id: string
  start_date: string
  end_date?: string
  status: 'Active' | 'Completed' | 'Cancelled'
  notes?: string
  created_at: string
  updated_at: string
}

export interface DashboardKPIs {
  applications_by_status: Array<{ status: string; count: number }>
  overdue_tasks_count: number
  fosters_by_availability: Array<{ availability: string; count: number }>
  total_applications: number
  total_active_fosters: number
}

export interface Pet {
  id: number
  pawlytics_id: string
  internal_id?: string
  name: string
  species: string
  breed?: string
  color?: string
  description?: string
  special_needs?: string
  gender?: string
  weight_lbs?: number
  altered?: boolean
  mixed?: boolean
  estimated_birth_date?: string
  good_with_cats?: boolean
  good_with_dogs?: boolean
  good_with_children?: boolean
  housetrained?: boolean
  needs_experienced_adopter?: boolean
  status: string
  adoption_fee_amount?: number
  adoption_fee_currency?: string
  location?: string
  images: string[]
  pawlytics_payload: Record<string, unknown>
  created_at: string
  updated_at: string
}

export interface PetEvent {
  id: number
  pet_id: number
  title: string
  description?: string
  event_type: 'medical' | 'appointment' | 'reminder' | 'other'
  event_date: string
  reminder_date?: string
  is_completed: boolean
  created_at: string
  updated_at: string
}

export type QuestionType = 'dropdown' | 'number' | 'text' | 'radio' | 'checkbox'
export type ApplicationType = 'foster' | 'adoption' | 'foster_profile'

export interface FosterProfileQuestion {
  id: number
  question_text: string
  question_type: QuestionType
  is_required: boolean
  order: number
  is_active: boolean
  options?: string[]
  helper_text?: string
  min_value?: number
  max_value?: number
  created_at: string
  updated_at: string
}

export interface ApplicationQuestion {
  id: number
  application_type: ApplicationType
  question_text: string
  question_type: QuestionType
  is_required: boolean
  order: number
  is_active: boolean
  options?: string[]
  helper_text?: string
  min_value?: number
  max_value?: number
  created_at: string
  updated_at: string
}
