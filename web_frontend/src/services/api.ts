
const API_BASE_URL = 'http://localhost:8000'

export type ChatRequest = {
  message: string
  voice: 'male' | 'female'
  private: boolean
}

export type ChatResponse = {
  status: string
  user_message: string
  ai_response: string
  file_data: unknown | null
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
