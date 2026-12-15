import { useEffect, useState } from 'react'
import { motion } from 'framer-motion'
import {
  Activity, AudioWaveform, Bot, Brain, CheckCircle2,
  ChevronRight, CircleHelp, Command, FileText, Folder,
  LayoutDashboard, Mail, Menu, Mic, Music2,
  Search, Settings, Shield, Sparkles, Volume2,
  Video, Monitor, X,  Send, Trash2, UserRound, Play,
} from 'lucide-react'
import {
  sendChatMessage,
  getMemories,
  deleteMemory,
  getHistory,
  clearHistory,
  type MemoryItem,
  type ConversationItem,
  type EmailData,
} from './services/api'
import './App.css'

type FileListingData = {
  total_authorized_folders?: number
  total_files?: number
  total_subfolders?: number
  results?: {
    folder_path?: string
    total_files?: number
    total_folders?: number
    folders?: string[]
    files?: string[]
  }[]
}

type ChatMessage = {
  id: number
  role: 'user' | 'assistant'
  text: string
  audioBase64?: string
  fileData?: FileListingData | null
  emailData?: EmailData | null
}
const agents = [
  { name: 'Task Manager', backendKey: 'task', description: 'Manage your daily tasks', icon: CheckCircle2, color: 'violet' },
  { name: 'Music Agent', backendKey: 'music', description: 'Control your music library', icon: Music2, color: 'pink' },
  { name: 'File Manager', backendKey: 'file', description: 'Manage files and folders', icon: Folder, color: 'blue' },
  { name: 'Document Agent', backendKey: 'document', description: 'Create and read documents', icon: FileText, color: 'orange' },
  { name: 'Browser Agent', backendKey: 'browser', description: 'Browse the web with ARIA', icon: Search, color: 'cyan' },
  { name: 'YouTube Agent', backendKey: 'youtube', description: 'Search and play videos', icon: Video, color: 'red' },
  { name: 'Windows Control', backendKey: 'windows_control', description: 'Control your PC', icon: Monitor, color: 'green' },
  { name: 'Email Agent', backendKey: 'email', description: 'Manage your emails', icon: Mail, color: 'purple' },
]

const navigation = [
  { name: 'Dashboard', icon: LayoutDashboard },
  { name: 'Chat with ARIA', icon: AudioWaveform },
  { name: 'AI Agents', icon: Bot },
  { name: 'Memory & Privacy', icon: Brain },
  { name: 'Settings', icon: Settings },
]

function App() {
  const [activePage, setActivePage] = useState('Dashboard')
  const [selectedAgent, setSelectedAgent] = useState('')
  const [voice, setVoice] = useState('Female')
  const [listeningPreview, setListeningPreview] = useState(false)
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [chatInput, setChatInput] = useState('')
  const [isTyping, setIsTyping] = useState(false)
  const [voicePreview, setVoicePreview] = useState(false)
  const [privateMode, setPrivateMode] = useState(false)
  // Memory & Privacy page states
  const [memories, setMemories] = useState<MemoryItem[]>([])
  const [conversations, setConversations] = useState<ConversationItem[]>([])

  const [isLoadingPrivacy, setIsLoadingPrivacy] = useState(false)
  const [privacyError, setPrivacyError] = useState('')
  const [privacyMessage, setPrivacyMessage] = useState('')
  const [isClearingHistory, setIsClearingHistory] = useState(false)

  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: 1,
      role: 'assistant',
      text: 'ආයුබෝවන්! මම ARIA. අද මම ඔයාට උදව් කරන්නේ කොහොමද?',
    },
  ])

  // Load Memory & Privacy data when the page is opened
  useEffect(() => {
    if (activePage !== 'Memory & Privacy') return

    const loadPrivacyData = async () => {
      setIsLoadingPrivacy(true)
      setPrivacyError('')
      setPrivacyMessage('')

      try {
        const [memoryData, historyData] = await Promise.all([
          getMemories(),
          getHistory(50),
        ])

        setMemories(memoryData.memories)
        setConversations(historyData.conversations)
      } catch (error) {
        const errorMessage =
          error instanceof Error
            ? error.message
            : 'Failed to load privacy data'

        setPrivacyError(errorMessage)
      } finally {
        setIsLoadingPrivacy(false)
      }
    }

    void loadPrivacyData()
  }, [activePage])
    
const handleSendMessage = async () => {
  const message = chatInput.trim()

  if (!message || isTyping) return

  const userMessage: ChatMessage = {
    id: Date.now(),
    role: 'user',
    text: message,
  }

  setMessages((previous) => [...previous, userMessage])
  setChatInput('')
  setIsTyping(true)

  try {
    const selectedAgentKey = agents.find(
      (agent) => agent.name === selectedAgent,
    )?.backendKey

    const response = await sendChatMessage({
      message,
      voice: voice.toLowerCase() as 'male' | 'female',
      private: privateMode,
      ...(selectedAgentKey && !privateMode
        ? { agent: selectedAgentKey }
        : {}),
    })

    if (response.status !== 'success') {
      throw new Error('ARIA response failed')
    }

    const assistantMessage: ChatMessage = {
      id: Date.now() + 1,
      role: 'assistant',
      text: response.ai_response,
      audioBase64: response.audio_base64,
      fileData: response.file_data as FileListingData | null,
      emailData: response.email_data,
    }

    setMessages((previous) => [...previous, assistantMessage])

  } catch (error) {
    const errorMessage =
      error instanceof Error ? error.message : 'Unknown error'

    setMessages((previous) => [
      ...previous,
      {
        id: Date.now() + 1,
        role: 'assistant',
        text: `ARIA connection error: ${errorMessage}`,
      },
    ])
  } finally {
    setIsTyping(false)
  }
}

const handlePlayAudio = (audioBase64: string) => {
  const audio = new Audio(
    `data:audio/wav;base64,${audioBase64}`
  )

  audio.play().catch((error) => {
    console.error('Audio playback failed:', error)
  })
}

const handleClearChat = () => {
    setMessages([
      {
        id: Date.now(),
        role: 'assistant',
        text: 'Chat එක අලුතින් පටන් ගමු! මම ඔයාට උදව් කරන්න සූදානම්.',
      },
    ])
    setIsTyping(false)
  }
  const selectedAgentInfo = agents.find(
    (agent) => agent.name === selectedAgent,
  )

  return (
    <div className="app-shell">
      <aside className={`sidebar ${sidebarOpen ? 'sidebar-open' : ''}`}>
        <div className="brand">
          <div className="brand-icon">
            <Sparkles size={23} />
          </div>
          <div>
            <h2>ARIA<span>.</span></h2>
            <p>PERSONAL AI ASSISTANT</p>
          </div>
          <button className="mobile-close" onClick={() => setSidebarOpen(false)}>
            <X size={20} />
          </button>
        </div>

        <div className="workspace-label">WORKSPACE</div>

        <nav className="nav-list">
          {navigation.map((item) => {
            const Icon = item.icon
            return (
              <button
                key={item.name}
                className={`nav-item ${activePage === item.name ? 'active' : ''}`}
                onClick={() => {
                  setActivePage(item.name)
                  setSidebarOpen(false)
                  setSelectedAgent('')
                }}
              >
                <Icon size={19} />
                <span>{item.name}</span>
                {activePage === item.name && <div className="nav-indicator" />}
              </button>
            )
          })}
        </nav>

        <div className="sidebar-bottom">
          <div className="privacy-card">
            <Shield size={19} />
            <div>
              <strong>Private by design</strong>
              <p>Your assistant, your data.</p>
            </div>
          </div>
          <div className="profile">
            <div className="profile-avatar">A</div>
            <div className="profile-info">
              <strong>ARIA User</strong>
              <span>Personal Workspace</span>
            </div>
            <CircleHelp size={18} className="help-icon" />
          </div>
        </div>
      </aside>

      {sidebarOpen && (
        <button
          className="sidebar-overlay"
          aria-label="Close sidebar"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      <main className="main-area">
        <header className="topbar">
          <div className="topbar-left">
            <button className="menu-button" onClick={() => setSidebarOpen(true)}>
              <Menu size={21} />
            </button>
            <div className="breadcrumb">Workspace <ChevronRight size={14} /> <strong>{activePage}</strong></div>
          </div>
          <div className="topbar-right">
            <div className="system-status">
              <span className="status-dot" />
              UI Preview
            </div>
            <button className="icon-button" title="Settings" onClick={() => setActivePage('Settings')}>
              <Settings size={19} />
            </button>
            <div className="top-avatar">A</div>
          </div>
        </header>

        <div className="page-content">
          {activePage === 'Dashboard' && (
            <>
              <section className="welcome-row">
                <div>
                  <div className="eyebrow"><Sparkles size={14} /> YOUR PERSONAL AI</div>
                  <h1>Welcome back<span>,</span><br />let's make things happen.</h1>
                  <p className="welcome-description">
                    Your personal Sinhala AI assistant is ready to help.
                  </p>
                </div>
                <div className="date-chip"><Activity size={15} /> ARIA WORKSPACE</div>
              </section>

              <section className="hero-panel">
                <div className="hero-copy">
                  <div className="online-label"><span className="status-dot" /> ARIA SYSTEM</div>
                  <h2>Your world.<br /><span>Your intelligence.</span></h2>
                  <p>
                    Talk naturally in Sinhala, Singlish or English.
                    Your personal AI assistant is here.
                  </p>
                  <button
                    className={`primary-button ${listeningPreview ? 'listening' : ''}`}
                    onClick={() => setListeningPreview(!listeningPreview)}
                  >
                    <Mic size={17} />
                    {listeningPreview ? 'Stop listening preview' : 'Try voice interaction'}
                  </button>
                  <span className="preview-note">
                    Visual preview only · Microphone integration coming next
                  </span>
                </div>

                <div className="orb-stage">
                  <div className={`orb-glow ${listeningPreview ? 'orb-active' : ''}`} />
                  <motion.div
                    className={`aria-orb ${listeningPreview ? 'orb-listening' : ''}`}
                    animate={{
                      y: [0, -12, 0],
                      scale: listeningPreview ? [1, 1.06, 1] : [1, 1.025, 1],
                    }}
                    transition={{ duration: 4, repeat: Infinity, ease: 'easeInOut' }}
                  >
                    <div className="orb-inner">
                      <div className="orb-core" />
                      <div className="orb-ring ring-one" />
                      <div className="orb-ring ring-two" />
                      <div className="orb-ring ring-three" />
                      <Sparkles className="orb-spark spark-one" size={19} />
                      <Sparkles className="orb-spark spark-two" size={13} />
                    </div>
                  </motion.div>
                  <div className="orb-caption">
                    <span className="orb-caption-dot" />
                    {listeningPreview ? 'LISTENING PREVIEW' : 'ARIA IS READY'}
                  </div>
                </div>
              </section>

              <section className="section-heading">
                <div>
                  <div className="eyebrow">CAPABILITIES</div>
                  <h2>Your AI agents</h2>
                  <p>Eight specialized agents in your personal assistant.</p>
                </div>
                <button className="text-button" onClick={() => setActivePage('AI Agents')}>
                  View all <ChevronRight size={16} />
                </button>
              </section>

              <section className="agent-grid">
                {agents.map((agent, index) => {
                  const Icon = agent.icon
                  return (
                    <motion.button
                      key={agent.name}
                      className={`agent-card ${selectedAgent === agent.name ? 'agent-selected' : ''}`}
                      onClick={() => {
                        setSelectedAgent(agent.name)
                        setActivePage('Chat with ARIA')
                        setSidebarOpen(false)
                      }}
                      initial={{ opacity: 0, y: 12 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ delay: index * 0.045 }}
                      whileHover={{ y: -4 }}
                    >
                      <div className={`agent-icon ${agent.color}`}><Icon size={21} /></div>
                      <div className="agent-card-text">
                        <strong>{agent.name}</strong>
                        <span>{agent.description}</span>
                      </div>
                      <ChevronRight size={17} className="agent-arrow" />
                    </motion.button>
                  )
                })}
              </section>

              {selectedAgentInfo && (
                <div className="selection-panel">
                  <div>
                    <strong>{selectedAgentInfo.name}</strong>
                    <p>{selectedAgentInfo.description}. Backend action integration is the next stage.</p>
                  </div>
                  <button onClick={() => setSelectedAgent('')} aria-label="Close agent details">
                    <X size={18} />
                  </button>
                </div>
              )}

              <section className="bottom-grid">
                <div className="content-card voice-card">
                  <div className="card-heading">
                    <div>
                      <div className="eyebrow">PERSONALIZATION</div>
                      <h3>Voice preferences</h3>
                    </div>
                    <Volume2 size={20} className="muted-icon" />
                  </div>
                  <p>Choose how ARIA will speak to you.</p>
                  <div className="voice-options">
                    {['Female', 'Male'].map((option) => (
                      <button
                        key={option}
                        className={`voice-option ${voice === option ? 'voice-active' : ''}`}
                        onClick={() => setVoice(option)}
                      >
                        <AudioWaveform size={17} />
                        {option}
                        {voice === option && <CheckCircle2 size={16} />}
                      </button>
                    ))}
                  </div>
                  <span className="preview-note">Saved locally in this page preview only.</span>
                </div>

                <div className="content-card privacy-summary">
                  <div className="card-heading">
                    <div>
                      <div className="eyebrow">YOUR CONTROL</div>
                      <h3>Privacy first</h3>
                    </div>
                    <Shield size={20} className="muted-icon" />
                  </div>
                  <p>Your personal assistant is designed around privacy and control.</p>
                  <div className="privacy-feature"><CheckCircle2 size={16} /> Private chat mode</div>
                  <div className="privacy-feature"><CheckCircle2 size={16} /> Authorized folder access</div>
                </div>
              </section>
            </>
          )}
                    {activePage === 'Chat with ARIA' && (
            <section className="chat-page">
              <div className="chat-heading">
                <div>
                  <div className="eyebrow">
                    <Sparkles size={14} /> YOUR AI COMPANION
                  </div>
                  <h1>
                    Chat with <span>ARIA.</span>
                    {selectedAgent && (
                      <span className="selected-agent-heading">
                        {' '}— {selectedAgent}
                      </span>
                    )}
                  </h1>
                  <p>Talk naturally in Sinhala, Singlish or English.</p>
                </div>

                <button
                  className="chat-clear-button"
                  onClick={handleClearChat}
                  disabled={isTyping}
                >
                  <Trash2 size={17} />
                  Clear chat
                </button>
              </div>

              <div className="chat-window">
                <div className="chat-window-header">
                  <div className="chat-aria-profile">
                    <div className="chat-aria-avatar">
                      <Sparkles size={20} />
                    </div>
                    <div>
                      <strong>ARIA Assistant</strong>
                      <span>
                        <i className="status-dot" /> Online · UI Preview
                      </span>
                    </div>
                  </div>

                  <div className="chat-private-toggle">
                    <Shield size={18} />

                    <span>Private Mode</span>

                    <button
                      type="button"
                      className={`private-switch ${privateMode ? 'active' : ''}`}
                      onClick={() => setPrivateMode((previous) => !previous)}
                      aria-label="Toggle Private Mode"
                      aria-pressed={privateMode}
                    >
                      <span className="private-switch-knob" />
                    </button>

                    <span className="private-status">
                      {privateMode ? 'ON' : 'OFF'}
                    </span>
                  </div>
                </div>

                <div className="chat-messages">
                  {messages.map((message) => {
                    const isUser = message.role === 'user'

                    return (
                      <motion.div
                        key={message.id}
                        className={`chat-message ${isUser ? 'user-message' : 'assistant-message'}`}
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                      >
                        <div className="chat-message-avatar">
                          {isUser ? (
                            <UserRound size={18} />
                          ) : (
                            <Sparkles size={18} />
                          )}
                        </div>

                        <div className="chat-message-content">
                          <span className="chat-sender">
                            {isUser ? 'You' : 'ARIA'}
                          </span>
                          <div className="chat-bubble">
                            {message.text}
                          </div>
                          {!isUser && message.fileData?.results?.map((folder, index) => (
                          <div className="file-list-card" key={`${folder.folder_path}-${index}`}>
                            <div className="file-list-header">
                              <Folder size={20} />
                              <div>
                                <strong>Authorized Folder</strong>
                                <p>{folder.folder_path}</p>
                              </div>
                            </div>

                            <div className="file-list-summary">
                              <span>{folder.total_folders ?? 0} Folders</span>
                              <span>{folder.total_files ?? 0} Files</span>
                            </div>

                            {folder.folders && folder.folders.length > 0 && (
                              <div className="file-list-section">
                                <strong>Folders</strong>
                                {folder.folders.map((name) => (
                                  <div className="file-list-item" key={name}>
                                    <Folder size={16} />
                                    <span>{name}</span>
                                  </div>
                                ))}
                              </div>
                            )}

                            {folder.files && folder.files.length > 0 && (
                              <div className="file-list-section">
                                <strong>Files</strong>
                                {folder.files.map((name) => (
                                  <div className="file-list-item" key={name}>
                                    <FileText size={16} />
                                    <span>{name}</span>
                                  </div>
                                ))}
                              </div>
                            )}
                          </div>
                        ))}
                        {!isUser && message.emailData && (
                          <div className="email-list-container">
                            <div className="email-list-summary">
                              <Mail size={20} />
                              <strong>
                                Latest {message.emailData.count} Emails
                              </strong>
                            </div>
                            {message.emailData.emails.map((email, index) => (
                              <details
                                className="email-list-card"
                                key={email.id || `${email.subject}-${index}`}
                              >
                                <summary className="email-list-header">
                                  <Mail size={18} />
                                  <strong>{email.subject || '(No subject)'}</strong>
                                  <span className="email-expand-icon">⌄</span>
                                </summary>

                                <div className="email-list-details">
                                  <p><strong>From:</strong> {email.sender}</p>
                                  <p><strong>To:</strong> {email.to}</p>
                                  <p><strong>Date:</strong> {email.date}</p>
                                </div>
                                <div className="email-list-snippet">
                                  {email.body || email.snippet || 'No email content available.'}
                                </div>
                              </details>
                            ))}

                          </div>
                        )}

                          {!isUser && message.audioBase64 && (
                          <button
                            className="chat-audio-button"
                            onClick={() => handlePlayAudio(message.audioBase64!)}
                            title="Play ARIA voice"
                          >
                            <Play size={16} />
                            <span>Listen to ARIA</span>
                          </button>
                        )}
                        </div>
                      </motion.div>
                    )
                  })}

                  {isTyping && (
                    <div className="chat-message assistant-message">
                      <div className="chat-message-avatar">
                        <Sparkles size={18} />
                      </div>
                      <div className="chat-message-content">
                        <span className="chat-sender">ARIA</span>
                        <div className="chat-bubble typing-bubble">
                          <span />
                          <span />
                          <span />
                        </div>
                      </div>
                    </div>
                  )}
                </div>

                <div className="chat-composer-area">
                  <div className="chat-composer">
                    <input
                      type="text"
                      value={chatInput}
                      onChange={(event) => setChatInput(event.target.value)}
                      onKeyDown={(event) => {
                        if (event.key === 'Enter') {
                          event.preventDefault()
                          handleSendMessage()
                        }
                      }}
                      placeholder="Message ARIA... / ARIA ට කතා කරන්න..."
                      aria-label="Message ARIA"
                    />

                    <button
                      className={`chat-mic-button ${voicePreview ? 'voice-preview-active' : ''}`}
                      onClick={() => setVoicePreview(!voicePreview)}
                      title="Voice preview"
                    >
                      <Mic size={19} />
                    </button>

                    <button
                      className="chat-send-button"
                      onClick={handleSendMessage}
                      disabled={!chatInput.trim() || isTyping}
                      title="Send message"
                    >
                      <Send size={18} />
                    </button>
                  </div>

                  <div className="chat-composer-footer">
                    <span>
                      {voicePreview
                        ? 'Voice preview active · Microphone not connected'
                        : 'ARIA can understand Sinhala, Singlish & English'}
                    </span>
                    <span>Enter to send</span>
                  </div>
                </div>
              </div>

              <div className="chat-audio-preview">
                <div className="audio-preview-icon">
                  <Volume2 size={20} />
                </div>
                <div className="audio-preview-text">
                  <strong>ARIA Voice Response</strong>
                  <span>Audio playback will be available after backend integration.</span>
                </div>
                <div className="audio-wave">
                  {Array.from({ length: 18 }).map((_, index) => (
                    <span
                      key={index}
                      style={{ height: `${8 + ((index * 13) % 22)}px` }}
                    />
                  ))}
                </div>
              </div>
            </section>
          )}
          {activePage === 'Memory & Privacy' && (
            <section className="privacy-page">
              <div className="privacy-heading">
                <div className="eyebrow">
                  <Brain size={14} /> YOUR PERSONAL DATA
                </div>
                <h1>Memory <span>& Privacy.</span></h1>
                <p>Manage what ARIA remembers and review your conversations.</p>
              </div>

              {isLoadingPrivacy && (
                <p className="privacy-status">Loading your privacy data...</p>
              )}

              {privacyError && (
                <p className="privacy-error">{privacyError}</p>
              )}

              {privacyMessage && (
                <p className="privacy-success">{privacyMessage}</p>
              )}

              <div className="privacy-section">
                <div className="privacy-section-heading">
                  <div>
                    <h2><Brain size={19} /> Saved Memories</h2>
                    <p>{memories.length} memories stored by ARIA</p>
                  </div>
                </div>

                <div className="privacy-list">
                  {memories.length === 0 ? (
                    <p className="privacy-empty">No saved memories found.</p>
                  ) : (
                    memories.map((memory) => (
                      <div className="privacy-item" key={memory.id}>
                        <div className="privacy-item-info">
                          <strong>{memory.memory_key.replace(/_/g, ' ')}</strong>
                          <span>{memory.memory_value}</span>
                        </div>

                        <button
                          className="privacy-delete"
                          onClick={async () => {
                            const confirmed = window.confirm(
                              'Delete this saved memory?'
                            )

                            if (!confirmed) return

                            try {
                              await deleteMemory(memory.id)
                              setMemories((previous) =>
                                previous.filter((item) => item.id !== memory.id)
                              )
                              setPrivacyMessage('Memory deleted successfully.')
                              setPrivacyError('')
                            } catch (error) {
                              setPrivacyError(
                                error instanceof Error
                                  ? error.message
                                  : 'Failed to delete memory'
                              )
                            }
                          }}
                          aria-label="Delete memory"
                        >
                          <Trash2 size={17} />
                        </button>
                      </div>
                    ))
                  )}
                </div>
              </div>

              <div className="privacy-section">
                <div className="privacy-section-heading">
                  <div>
                    <h2><Activity size={19} /> Conversation History</h2>
                    <p>{conversations.length} conversations stored</p>
                  </div>

                  <button
                    className="privacy-clear-button"
                    disabled={isClearingHistory || conversations.length === 0}
                    onClick={async () => {
                      const confirmed = window.confirm(
                        'Are you sure you want to clear all conversation history?'
                      )

                      if (!confirmed) return

                      setIsClearingHistory(true)

                      try {
                        await clearHistory()
                        setConversations([])
                        setPrivacyMessage('Conversation history cleared successfully.')
                        setPrivacyError('')
                      } catch (error) {
                        setPrivacyError(
                          error instanceof Error
                            ? error.message
                            : 'Failed to clear history'
                        )
                      } finally {
                        setIsClearingHistory(false)
                      }
                    }}
                  >
                    <Trash2 size={16} />
                    {isClearingHistory ? 'Clearing...' : 'Clear History'}
                  </button>
                </div>

                <div className="privacy-list">
                  {conversations.length === 0 ? (
                    <p className="privacy-empty">No conversation history found.</p>
                  ) : (
                    conversations.map((conversation) => (
                      <div className="privacy-conversation" key={conversation.id}>
                        <div className="privacy-conversation-date">
                          {conversation.created_at}
                        </div>

                        <div className="privacy-message user">
                          <strong>You</strong>
                          <p>{conversation.user_message}</p>
                        </div>

                        <div className="privacy-message assistant">
                          <strong>ARIA</strong>
                          <p>{conversation.assistant_response}</p>
                        </div>
                      </div>
                    ))
                  )}
                </div>
              </div>
            </section>
          )}
          {activePage !== 'Dashboard' &&
            activePage !== 'Chat with ARIA' &&
            activePage !== 'Memory & Privacy' && (
            <section className="placeholder-page">
              <div className="placeholder-icon"><Command size={27} /></div>
              <div className="eyebrow">ARIA WORKSPACE</div>
              <h1>{activePage}</h1>
              <p>
                This section will be connected to your existing ARIA backend
                in the next implementation stages.
              </p>
              {activePage === 'AI Agents' && (
              <div className="agent-grid placeholder-agents">
                {agents.map((agent) => {
                  const Icon = agent.icon

                  return (
                    <div
                      className="agent-card"
                      key={agent.name}
                      onClick={() => {
                        setSelectedAgent(agent.name)
                        setActivePage('Chat with ARIA')
                        setSidebarOpen(false)
                      }}
                      role="button"
                      tabIndex={0}
                    >
                      <div className={`agent-icon ${agent.color}`}>
                        <Icon size={21} />
                      </div>

                      <div className="agent-card-text">
                        <strong>{agent.name}</strong>
                        <span>{agent.description}</span>
                      </div>
                    </div>
                  )
                })}
              </div>
            )}
            </section>
          )}
        </div>

        <footer className="footer">
          <span><Sparkles size={13} /> ARIA · PERSONAL AI ASSISTANT</span>
          <span>Built for your world <span className="footer-heart">♥</span></span>
        </footer>
      </main>
    </div>
  )
}

export default App