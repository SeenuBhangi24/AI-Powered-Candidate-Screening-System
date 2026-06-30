import React, { useState, useEffect, useRef } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { motion, AnimatePresence } from 'framer-motion'
import axios from 'axios'
import { 
  Send, AlertCircle, Clock, CheckCircle2, ChevronRight,
  BookOpen, HelpCircle, User, ShieldAlert, Award, FileText, Brain
} from 'lucide-react'

const API_BASE = 'http://localhost:8000/api'
const SECONDS_PER_QUESTION = 180

export default function Interview() {
  const { sessionId } = useParams()
  const navigate = useNavigate()
  const chatEndRef = useRef(null)

  // Session Data & Q&A
  const [role, setRole] = useState('')
  const [candidateName, setCandidateName] = useState('')
  const [currentQuestion, setCurrentQuestion] = useState(null)
  const [questionIndex, setQuestionIndex] = useState(0)
  const [totalQuestions, setTotalQuestions] = useState(5)
  const [answer, setAnswer] = useState('')
  
  // Timers and UI Control
  const [timeLeft, setTimeLeft] = useState(SECONDS_PER_QUESTION)
  const [isLoading, setIsLoading] = useState(true)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [error, setError] = useState(null)
  
  // Feedback states for immediate display
  const [showFeedback, setShowFeedback] = useState(false)
  const [latestFeedback, setLatestFeedback] = useState(null)
  const [transcript, setTranscript] = useState([])

  // Load session state on mount
  useEffect(() => {
    // Read cached info
    const cached = localStorage.getItem('screener_session')
    if (cached) {
      try {
        const parsed = JSON.parse(cached)
        if (parsed.sessionId === sessionId) {
          setRole(parsed.role)
          setCandidateName(parsed.candidateName)
        }
      } catch (e) {
        console.error('Error parsing session cache:', e)
      }
    }
    
    fetchSessionState()
  }, [sessionId])

  // Timer Countdown Effect
  useEffect(() => {
    if (isLoading || showFeedback || isSubmitting) return

    const timer = setInterval(() => {
      setTimeLeft((prev) => {
        if (prev <= 1) {
          clearInterval(timer)
          // Time's up - auto submit current response or blank
          autoSubmitAnswer()
          return 0
        }
        return prev - 1
      })
    }, 1000)

    return () => clearInterval(timer)
  }, [isLoading, showFeedback, isSubmitting, currentQuestion])

  // Scroll to bottom helper
  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [transcript, isLoading, showFeedback])

  const fetchSessionState = async () => {
    setIsLoading(true)
    setError(null)
    try {
      const response = await axios.get(`${API_BASE}/interview/session/${sessionId}`)
      const data = response.data
      
      if (data.is_completed) {
        // Already completed, route to report
        navigate(`/report/${sessionId}`)
        return
      }

      setRole(data.target_role)
      setTotalQuestions(data.total_questions)
      setQuestionIndex(data.question_index)
      setCurrentQuestion(data.current_question)
      setTimeLeft(SECONDS_PER_QUESTION)
      
      // Seed initial transcript from existing session
      // In a production app, we would load existing transcript from server too.
      setTranscript([
        {
          type: 'bot',
          content: data.current_question.content,
          metadata: data.current_question.metadata
        }
      ])
    } catch (err) {
      setError('Failed to reload interview session. Make sure backend is running.')
      console.error(err)
    } finally {
      setIsLoading(false)
    }
  }

  const autoSubmitAnswer = () => {
    submitAnswer(answer.trim() || "(No answer submitted before timer expired.)")
  }

  const submitAnswer = async (ansText) => {
    if (!ansText) return
    
    setIsSubmitting(true)
    setError(null)
    
    // Add user response to transcript
    setTranscript(prev => [...prev, { type: 'user', content: ansText }])

    try {
      const response = await axios.post(`${API_BASE}/interview/answer`, {
        session_id: sessionId,
        answer: ansText
      })
      
      const { feedback, next_question, is_completed } = response.data
      setLatestFeedback(feedback)
      setShowFeedback(true)
      
      // Add evaluation feedback to transcript
      setTranscript(prev => [...prev, { 
        type: 'feedback', 
        content: `Score: ${feedback.score}/10\n${feedback.feedback}`,
        covered: feedback.concepts_covered,
        missing: feedback.missing_concepts
      }])

      // Reset values
      setAnswer('')
      
      // Delay before moving to the next question or finishing
      setTimeout(() => {
        setShowFeedback(false)
        if (is_completed) {
          navigate(`/report/${sessionId}`)
        } else if (next_question) {
          setQuestionIndex(next_question.question_index)
          setCurrentQuestion(next_question)
          setTimeLeft(SECONDS_PER_QUESTION)
          setTranscript(prev => [...prev, {
            type: 'bot',
            content: next_question.content,
            metadata: next_question.metadata
          }])
        }
      }, 5000)

    } catch (err) {
      setError('Error submitting answer. Please verify connection.')
      console.error(err)
    } finally {
      setIsSubmitting(false)
    }
  }

  const formatTime = (seconds) => {
    const mins = Math.floor(seconds / 60)
    const secs = seconds % 60
    return `${mins}:${secs.toString().padStart(2, '0')}`
  }

  const formatRoleName = (id) => {
    if (!id) return ''
    return id.split('_').map(word => word.charAt(0).toUpperCase() + word.slice(1)).join(' ')
  }

  // Visual cues for low time
  const isTimeCritical = timeLeft < 30
  
  return (
    <div className="max-w-4xl mx-auto px-4 py-8 sm:px-6 lg:px-8 flex-grow flex flex-col justify-between w-full h-[calc(100vh-4rem)]">
      {/* Header bar */}
      <div className="glass-panel p-4 flex items-center justify-between mb-4 border-slate-800">
        <div>
          <div className="flex items-center space-x-2">
            <span className="h-2 w-2 rounded-full bg-emerald-500 animate-ping"></span>
            <span className="text-xs uppercase tracking-wider text-slate-400 font-semibold">Active Technical Screening</span>
          </div>
          <h2 className="text-sm font-bold text-white mt-0.5">
            {candidateName || "Candidate"} &bull; <span className="text-brandBlue">{formatRoleName(role)}</span>
          </h2>
        </div>

        {/* Question progress and timer */}
        <div className="flex items-center space-x-4">
          <div className="text-right">
            <span className="text-[10px] uppercase font-semibold text-slate-500">Progress</span>
            <div className="text-sm font-bold text-white">
              Q{questionIndex} <span className="text-slate-600">/</span> {totalQuestions}
            </div>
          </div>

          <div className={`flex items-center space-x-2 px-3.5 py-2 rounded-xl border ${
            isTimeCritical 
              ? 'bg-rose-500/10 border-rose-500/30 text-rose-400 animate-pulse' 
              : 'bg-slate-950/80 border-slate-800 text-slate-200'
          }`}>
            <Clock className="h-4 w-4" />
            <span className="font-mono font-bold text-sm">{formatTime(timeLeft)}</span>
          </div>
        </div>
      </div>

      {/* Chat Transcript Area */}
      <div className="flex-grow glass-panel p-6 overflow-y-auto mb-4 border-slate-800/80 flex flex-col space-y-4 max-h-[55vh]">
        {transcript.map((item, idx) => {
          if (item.type === 'bot') {
            return (
              <motion.div 
                key={idx}
                className="flex items-start gap-3.5 max-w-[85%]"
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
              >
                <div className="h-8 w-8 rounded-lg bg-brandBlue/10 border border-brandBlue/20 flex items-center justify-center shrink-0">
                  <Brain className="h-4.5 w-4.5 text-brandBlue" />
                </div>
                <div className="bg-slate-900/80 border border-slate-800 px-4 py-3 rounded-2xl rounded-tl-none">
                  <p className="text-sm text-slate-200 leading-relaxed font-sans">{item.content}</p>
                  
                  {/* RAG metadata display */}
                  {item.metadata && (
                    <div className="mt-3 pt-2.5 border-t border-slate-800/60 flex flex-wrap items-center gap-x-3 gap-y-1.5 text-[9px] text-slate-500">
                      <span className="flex items-center gap-1 bg-slate-950/60 px-2 py-0.5 rounded border border-slate-850">
                        <BookOpen className="h-2.5 w-2.5 text-brandCyan" />
                        {item.metadata.reference_book}
                      </span>
                      {item.metadata.chapter && (
                        <span>Chapter: {item.metadata.chapter}</span>
                      )}
                      {item.metadata.page_number > 0 && (
                        <span>Page: {item.metadata.page_number}</span>
                      )}
                      <span>Score: {int(item.metadata.similarity_score * 100)}%</span>
                    </div>
                  )}
                </div>
              </motion.div>
            )
          } else if (item.type === 'user') {
            return (
              <motion.div 
                key={idx}
                className="flex items-start gap-3.5 max-w-[85%] self-end flex-row-reverse"
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
              >
                <div className="h-8 w-8 rounded-lg bg-brandPurple/10 border border-brandPurple/20 flex items-center justify-center shrink-0">
                  <User className="h-4.5 w-4.5 text-brandPurple" />
                </div>
                <div className="bg-brandPurple/10 border border-brandPurple/20 px-4 py-3 rounded-2xl rounded-tr-none text-slate-200">
                  <p className="text-sm leading-relaxed">{item.content}</p>
                </div>
              </motion.div>
            )
          } else if (item.type === 'feedback') {
            return (
              <motion.div 
                key={idx}
                className="flex items-start gap-3.5 max-w-[80%] self-center"
                initial={{ opacity: 0, scale: 0.98 }}
                animate={{ opacity: 1, scale: 1 }}
              >
                <div className="bg-slate-950/90 border border-slate-850/80 p-4 rounded-xl shadow-glass flex flex-col space-y-2.5">
                  <div className="flex items-center space-x-2 text-brandCyan text-xs font-bold uppercase tracking-wider">
                    <Award className="h-4 w-4" />
                    <span>Real-time Response Analysis</span>
                  </div>
                  <pre className="text-xs text-slate-300 whitespace-pre-wrap font-sans leading-relaxed">
                    {item.content}
                  </pre>
                  <div className="flex flex-wrap gap-1.5 pt-1.5 border-t border-slate-900 text-[9px]">
                    {item.covered.map((c, i) => (
                      <span key={i} className="bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 px-2 py-0.5 rounded-full">
                        + {c}
                      </span>
                    ))}
                    {item.missing.map((c, i) => (
                      <span key={i} className="bg-rose-500/10 border border-rose-500/20 text-rose-400 px-2 py-0.5 rounded-full">
                        - {c}
                      </span>
                    ))}
                  </div>
                </div>
              </motion.div>
            )
          }
          return null
        })}

        {/* Dynamic Typing / Evaluating State */}
        {(showFeedback || isSubmitting) && (
          <div className="flex items-start gap-3.5 max-w-[80%]">
            <div className="h-8 w-8 rounded-lg bg-brandBlue/10 border border-brandBlue/20 flex items-center justify-center shrink-0">
              <Brain className="h-4.5 w-4.5 text-brandBlue" />
            </div>
            <div className="bg-slate-900/60 border border-slate-800/80 px-4 py-3 rounded-2xl rounded-tl-none flex items-center space-x-2 h-10">
              <span className="text-xs text-slate-400">
                {isSubmitting ? 'Evaluating response...' : 'Synthesizing next adaptive question...'}
              </span>
              <div className="flex items-center">
                <div className="typing-dot"></div>
                <div className="typing-dot"></div>
                <div className="typing-dot"></div>
              </div>
            </div>
          </div>
        )}

        <div ref={chatEndRef} />
      </div>

      {/* Input Form Area */}
      <div className="glass-panel p-4 border-slate-800/80">
        <form 
          onSubmit={(e) => {
            e.preventDefault()
            submitAnswer(answer.trim())
          }}
          className="flex flex-col space-y-3"
        >
          {error && (
            <div className="p-3 bg-rose-500/10 border border-rose-500/20 text-rose-400 rounded-lg text-xs flex items-center gap-2">
              <AlertCircle className="h-4 w-4" />
              <span>{error}</span>
            </div>
          )}

          <div className="flex items-end gap-3 bg-slate-950/80 border border-slate-850 p-2.5 rounded-xl">
            <textarea
              value={answer}
              onChange={(e) => setAnswer(e.target.value)}
              placeholder="Type your structured technical response here..."
              disabled={isSubmitting || showFeedback}
              className="flex-grow bg-transparent text-sm text-slate-200 outline-none resize-none min-h-[4.5rem] max-h-[8rem] px-2 py-1 leading-relaxed font-sans placeholder-slate-500 disabled:opacity-50"
              onKeyDown={(e) => {
                if (e.key === 'Enter' && !e.shiftKey) {
                  e.preventDefault()
                  if (answer.trim() && !isSubmitting && !showFeedback) {
                    submitAnswer(answer.trim())
                  }
                }
              }}
            />
            <button
              type="submit"
              disabled={!answer.trim() || isSubmitting || showFeedback}
              className="p-3 bg-gradient-to-tr from-brandBlue to-brandPurple hover:shadow-neon/20 hover:scale-[1.03] active:scale-[0.97] text-white rounded-lg flex items-center justify-center shrink-0 transition-all duration-300 disabled:opacity-30 disabled:scale-100 disabled:shadow-none"
            >
              <Send className="h-4 w-4" />
            </button>
          </div>
          <div className="flex justify-between items-center text-[10px] text-slate-500 px-1">
            <span>Press <span className="font-semibold text-slate-400">Enter</span> to send. Shift+Enter for new line.</span>
            <span>Character count: {answer.length}</span>
          </div>
        </form>
      </div>
    </div>
  )
}

// Simple absolute integer parser helper
function int(val) {
  return Math.round(Number(val) || 0)
}
