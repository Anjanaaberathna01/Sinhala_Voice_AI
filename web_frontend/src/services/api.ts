
const API_BASE_URL = 'http://localhost:8000'

export type ChatRequest = {
  message: string
  voice: 'male' | 'female'
  private: boolean
  agent?: string
}


export type EmailItem = {
  id: string
  thread_id: string
  sender: string
  to: string
  subject: string
  date: string
  snippet: string
  body: string
}

export type EmailData = {
  count: number
  emails: EmailItem[]
}

export type ChatResponse = {
  status: string
  user_message: string
  ai_response: string
  file_data: unknown | null
  email_data: EmailData | null
  voice: 'male' | 'female'
  audio_format: 'wav'
  audio_base64: string
  private: boolean
  performance: {
    llm_seconds: number
    tts_seconds: number
    encoding_seconds: number
    total_seconds: number
  }
}


export async function sendChatMessage(
  data: ChatRequest
): Promise<ChatResponse> {
  const response = await fetch(`${API_BASE_URL}/chat`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(data),
  })

  if (!response.ok) {
    const errorData = await response.json().catch(() => null)

    throw new Error(
      errorData?.detail || `Server error: ${response.status}`
    )
  }

  return response.json()
}

// ==========================================
// MEMORY & HISTORY TYPES
// ==========================================

export type MemoryItem = {
  id: number
  memory_key: string
  memory_value: string
}

export type ConversationItem = {
  id: number
  user_message: string
  assistant_response: string
  created_at: string
}

export type MemoriesResponse = {
  status: string
  total: number
  memories: MemoryItem[]
}

export type HistoryResponse = {
  status: string
  total: number
  conversations: ConversationItem[]
}

export type ApiActionResponse = {
  status: string
  message: string
}

// ==========================================
// GET SAVED MEMORIES
// ==========================================

export async function getMemories(): Promise<MemoriesResponse> {
  const response = await fetch(`${API_BASE_URL}/memories`)

  if (!response.ok) {
    throw new Error('Failed to load memories')
  }

  return response.json()
}

// ==========================================
// DELETE A MEMORY
// ==========================================

export async function deleteMemory(
  memoryId: number
): Promise<ApiActionResponse> {
  const response = await fetch(
    `${API_BASE_URL}/memories/${memoryId}`,
    { method: 'DELETE' }
  )

  if (!response.ok) {
    throw new Error('Failed to delete memory')
  }

  return response.json()
}

// ==========================================
// GET CONVERSATION HISTORY
// ==========================================

export async function getHistory(
  limit: number = 50
): Promise<HistoryResponse> {
  const response = await fetch(
    `${API_BASE_URL}/history?limit=${limit}`
  )

  if (!response.ok) {
    throw new Error('Failed to load conversation history')
  }

  return response.json()
}

// ==========================================
// CLEAR CONVERSATION HISTORY
// ==========================================

export async function clearHistory(): Promise<ApiActionResponse> {
  const response = await fetch(`${API_BASE_URL}/history`, {
    method: 'DELETE',
  })

  if (!response.ok) {
    throw new Error('Failed to clear conversation history')
  }

  return response.json()
}
