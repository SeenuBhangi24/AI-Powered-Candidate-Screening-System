import React, { useState, useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import { motion, AnimatePresence } from 'framer-motion'
import axios from 'axios'
import { 
  UploadCloud, FileText, CheckCircle2, ChevronRight, AlertCircle, 
  Cpu, Database, Layout, Brain, User, Mail, Phone, Code, Layers 
} from 'lucide-react'

// Constants for backend URL
const API_BASE = 'http://localhost:8000/api'

const ROLES = [
  {
    id: 'ai_ml',
    title: 'AI/ML Engineer',
    desc: 'Focuses on retrieval models, deep learning, embeddings, and FAISS pipelines.',
    icon: Brain,
    color: 'from-blue-500 to-cyan-400',
    books: ['Mitchell: Machine Learning', 'Burkov: 100-Page ML Book', 'Theobald: ML Absolute Beginners']
  },
  {
    id: 'data_science',
    title: 'Data Scientist',
    desc: 'Focuses on statistical modeling, algorithms, pre-processing, and regressions.',
    icon: Cpu,
    color: 'from-emerald-500 to-teal-400',
    books: ['Müller: ML with Python', 'Brownlee: Master ML Algorithms']
  },
  {
    id: 'backend',
    title: 'Backend Engineer',
    desc: 'Focuses on ACID transactions, LSM-trees, replication, and software design.',
    icon: Database,
    color: 'from-indigo-500 to-purple-400',
    books: ['Kleppmann: DDIA', 'Martin: Clean Architecture']
  },
  {
    id: 'full_stack',
    title: 'Full Stack Developer',
    desc: 'Focuses on client-server protocols, client routing, and state hydration.',
    icon: Layout,
    color: 'from-rose-500 to-pink-400',
    books: ['Full Stack Web Development Patterns', 'React Design Patterns']
  }
]

export default function Home() {
  const navigate = useNavigate()
  const fileInputRef = useRef(null)
  
  // States
  const [selectedRole, setSelectedRole] = useState(null)
  const [file, setFile] = useState(null)
  const [dragActive, setDragActive] = useState(false)
  const [uploadProgress, setUploadProgress] = useState(0)
  const [isUploading, setIsUploading] = useState(false)
  const [candidateInfo, setCandidateInfo] = useState(null)
  const [candidateId, setCandidateId] = useState(null)
  const [error, setError] = useState(null)
  const [isStarting, setIsStarting] = useState(false)

  // Drag and drop handlers
  const handleDrag = (e) => {
    e.preventDefault()
    e.stopPropagation()
    if (e.type === "dragenter" || e.type === "dragover") {
      setDragActive(true)
    } else if (e.type === "dragleave") {
      setDragActive(false)
    }
  }

  const handleDrop = (e) => {
    e.preventDefault()
    e.stopPropagation()
    setDragActive(false)
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      processFile(e.dataTransfer.files[0])
    }
  }

  const handleFileChange = (e) => {
    if (e.target.files && e.target.files[0]) {
      processFile(e.target.files[0])
    }
  }

  const triggerFileInput = () => {
    fileInputRef.current.click()
  }

  // Upload and parse resume
  const processFile = async (selectedFile) => {
    const ext = selectedFile.name.split('.').pop().toLowerCase()
    if (ext !== 'pdf' && ext !== 'txt') {
      setError('Only PDF and TXT file formats are accepted.')
      return
    }
    
    setFile(selectedFile)
    setError(null)
    setIsUploading(true)
    setUploadProgress(10)
    
    const formData = new FormData()
    formData.append('file', selectedFile)

    try {
      // Simulate progress bar updates
      const timer = setInterval(() => {
        setUploadProgress((prev) => {
          if (prev >= 90) {
            clearInterval(timer)
            return 90
          }
          return prev + 15
        })
      }, 200)

      const response = await axios.post(`${API_BASE}/resume/upload`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      })

      clearInterval(timer)
      setUploadProgress(100)
      
      // Auto-extract candidate info
      setTimeout(() => {
        setIsUploading(false)
        setCandidateInfo(response.data.candidate_info)
        // Store candidate temporarily or prepare to post
      }, 500)
    } catch (err) {
      setIsUploading(false)
      setError(err.response?.data?.detail || 'Error uploading and parsing resume. Please try again.')
      console.error('Error uploading resume:', err.message)
    }
  }

  // Handle manual input updates
  const handleInputChange = (field, value) => {
    setCandidateInfo(prev => ({
      ...prev,
      [field]: value
    }))
  }

  const handleArrayInputChange = (field, index, value) => {
    setCandidateInfo(prev => {
      const copy = [...prev[field]]
      copy[index] = value
      return { ...prev, [field]: copy }
    })
  }

  const addArrayItem = (field) => {
    setCandidateInfo(prev => ({
      ...prev,
      [field]: [...prev[field], '']
    }))
  }



  return (
    <div className="max-w-6xl mx-auto px-4 py-8 sm:px-6 lg:px-8 flex-grow flex flex-col justify-center">
      {/* Hero Section */}
      <div className="text-center mb-12">
        <motion.h1 
          className="text-4xl sm:text-5xl font-extrabold bg-gradient-to-r from-brandBlue via-brandPurple to-brandCyan bg-clip-text text-transparent mb-4"
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6 }}
        >
          AI-Powered Role-Based Screening
        </motion.h1>
        <motion.p 
          className="text-lg text-slate-400 max-w-2xl mx-auto"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.2, duration: 0.6 }}
        >
          Upload your resume, select a target job role, and participate in an adaptive technical screening grounded in textbook knowledge bases.
        </motion.p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 items-start">
        {/* Left Side: Upload & Role Selection */}
        <div className="space-y-6">
          {/* Upload Section */}
          <div className="glass-panel p-6">
            <h2 className="text-lg font-bold text-white mb-4 flex items-center gap-2">
              <UploadCloud className="h-5 w-5 text-brandBlue" />
              1. Upload Technical Resume
            </h2>

            <div 
              className={`border-2 border-dashed rounded-xl p-8 text-center cursor-pointer transition-all duration-300 ${
                dragActive 
                  ? 'border-brandBlue bg-brandBlue/5 shadow-neon/10' 
                  : 'border-slate-800 hover:border-slate-700 bg-slate-950/40'
              }`}
              onDragEnter={handleDrag}
              onDragOver={handleDrag}
              onDragLeave={handleDrag}
              onDrop={handleDrop}
              onClick={triggerFileInput}
            >
              <input 
                ref={fileInputRef}
                type="file" 
                className="hidden" 
                accept=".pdf,.txt"
                onChange={handleFileChange}
              />
              
              {!file ? (
                <div className="space-y-3">
                  <UploadCloud className="mx-auto h-12 w-12 text-slate-500" />
                  <div className="text-slate-300 font-medium">
                    Drag and drop resume here, or <span className="text-brandBlue underline">browse</span>
                  </div>
                  <p className="text-xs text-slate-500">Supports PDF or TXT formats (Max 5MB)</p>
                </div>
              ) : (
                <div className="space-y-3">
                  <FileText className="mx-auto h-12 w-12 text-brandBlue animate-pulse" />
                  <div className="text-slate-200 font-medium truncate max-w-xs mx-auto">{file.name}</div>
                  <div className="text-xs text-slate-400">File loaded successfully.</div>
                </div>
              )}
            </div>

            {/* Uploading progress indicator */}
            {isUploading && (
              <div className="mt-4 space-y-2">
                <div className="flex justify-between text-xs text-slate-400">
                  <span>Parsing resume with Groq AI...</span>
                  <span>{uploadProgress}%</span>
                </div>
                <div className="w-full bg-slate-800 rounded-full h-1.5 overflow-hidden">
                  <div className="bg-brandBlue h-1.5 transition-all duration-300" style={{ width: `${uploadProgress}%` }}></div>
                </div>
              </div>
            )}

            {error && (
              <div className="mt-4 p-3 bg-rose-500/10 border border-rose-500/20 text-rose-400 rounded-lg text-xs flex items-center gap-2">
                <AlertCircle className="h-4 w-4 shrink-0" />
                <span>{error}</span>
              </div>
            )}
          </div>

          {/* Role Selection */}
          <div className="glass-panel p-6">
            <h2 className="text-lg font-bold text-white mb-4 flex items-center gap-2">
              <Layers className="h-5 w-5 text-brandPurple" />
              2. Select Target Job Role
            </h2>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              {ROLES.map((role) => {
                const Icon = role.icon
                const isSelected = selectedRole === role.id
                return (
                  <div
                    key={role.id}
                    className={`p-4 rounded-xl cursor-pointer transition-all duration-300 border ${
                      isSelected 
                        ? `bg-slate-900 border-brandBlue shadow-neon/15 scale-[1.02]` 
                        : 'bg-slate-950/40 border-slate-800/80 hover:border-slate-700'
                    }`}
                    onClick={() => {
                      setSelectedRole(role.id)
                      setError(null)
                    }}
                  >
                    <div className="flex items-center space-x-3 mb-2">
                      <div className={`p-2 rounded-lg bg-gradient-to-tr ${role.color} text-white`}>
                        <Icon className="h-5 w-5" />
                      </div>
                      <h3 className="font-bold text-sm text-white">{role.title}</h3>
                    </div>
                    <p className="text-xs text-slate-400 leading-normal">{role.desc}</p>
                    {isSelected && (
                      <div className="mt-3 pt-2.5 border-t border-slate-800 text-[10px] text-brandBlue">
                        <span className="font-semibold text-slate-300">RAG Sources:</span> {role.books.join(', ')}
                      </div>
                    )}
                  </div>
                )
              })}
            </div>
          </div>
        </div>

        {/* Right Side: Parsed Details Preview & Start Action */}
        <div className="glass-panel p-6 h-full flex flex-col">
          <h2 className="text-lg font-bold text-white mb-4 flex items-center gap-2">
            <User className="h-5 w-5 text-brandCyan" />
            3. Review Extracted Information
          </h2>

          {!candidateInfo ? (
            <div className="flex-grow flex flex-col items-center justify-center text-center p-8 border border-slate-800/60 rounded-xl bg-slate-950/20">
              <Brain className="h-16 w-16 text-slate-700 mb-3" />
              <p className="text-slate-400 text-sm max-w-xs">
                Upload your resume to automatically extract structured candidate data.
              </p>
            </div>
          ) : (
            <div className="flex-grow space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="text-[10px] uppercase tracking-wider text-slate-500 font-semibold block mb-1">Name</label>
                  <div className="flex items-center space-x-2 bg-slate-950/60 border border-slate-800 px-3 py-2 rounded-lg">
                    <User className="h-4 w-4 text-slate-500" />
                    <input 
                      type="text" 
                      value={candidateInfo.name} 
                      onChange={(e) => handleInputChange('name', e.target.value)}
                      className="bg-transparent text-sm text-slate-200 outline-none w-full"
                    />
                  </div>
                </div>

                <div>
                  <label className="text-[10px] uppercase tracking-wider text-slate-500 font-semibold block mb-1">Email</label>
                  <div className="flex items-center space-x-2 bg-slate-950/60 border border-slate-800 px-3 py-2 rounded-lg">
                    <Mail className="h-4 w-4 text-slate-500" />
                    <input 
                      type="email" 
                      value={candidateInfo.email} 
                      onChange={(e) => handleInputChange('email', e.target.value)}
                      className="bg-transparent text-sm text-slate-200 outline-none w-full"
                    />
                  </div>
                </div>

                <div>
                  <label className="text-[10px] uppercase tracking-wider text-slate-500 font-semibold block mb-1">Phone</label>
                  <div className="flex items-center space-x-2 bg-slate-950/60 border border-slate-800 px-3 py-2 rounded-lg">
                    <Phone className="h-4 w-4 text-slate-500" />
                    <input 
                      type="text" 
                      value={candidateInfo.phone} 
                      onChange={(e) => handleInputChange('phone', e.target.value)}
                      className="bg-transparent text-sm text-slate-200 outline-none w-full"
                    />
                  </div>
                </div>

                <div>
                  <label className="text-[10px] uppercase tracking-wider text-slate-500 font-semibold block mb-1">Experience Level</label>
                  <div className="flex items-center space-x-2 bg-slate-950/60 border border-slate-800 px-3 py-2 rounded-lg">
                    <Cpu className="h-4 w-4 text-slate-500" />
                    <select 
                      value={candidateInfo.experience_level} 
                      onChange={(e) => handleInputChange('experience_level', e.target.value)}
                      className="bg-transparent text-sm text-slate-200 outline-none w-full"
                    >
                      <option className="bg-slate-900" value="Entry-level">Entry-level</option>
                      <option className="bg-slate-900" value="Mid-level">Mid-level</option>
                      <option className="bg-slate-900" value="Senior">Senior</option>
                    </select>
                  </div>
                </div>
              </div>

              <div>
                <label className="text-[10px] uppercase tracking-wider text-slate-500 font-semibold block mb-1">Primary Tech Stack</label>
                <div className="flex items-center space-x-2 bg-slate-950/60 border border-slate-800 px-3 py-2 rounded-lg">
                  <Code className="h-4 w-4 text-slate-500" />
                  <input 
                    type="text" 
                    value={candidateInfo.primary_stack} 
                    onChange={(e) => handleInputChange('primary_stack', e.target.value)}
                    className="bg-transparent text-sm text-slate-200 outline-none w-full"
                  />
                </div>
              </div>

              <div>
                <div className="flex justify-between items-center mb-1">
                  <label className="text-[10px] uppercase tracking-wider text-slate-500 font-semibold">Key Skills</label>
                  <button 
                    type="button" 
                    onClick={() => addArrayItem('skills')}
                    className="text-[10px] text-brandBlue hover:underline"
                  >
                    + Add Skill
                  </button>
                </div>
                <div className="flex flex-wrap gap-2 max-h-32 overflow-y-auto p-1.5 bg-slate-950/40 border border-slate-800/80 rounded-lg">
                  {candidateInfo.skills.map((skill, idx) => (
                    <input
                      key={idx}
                      type="text"
                      value={skill}
                      onChange={(e) => handleArrayInputChange('skills', idx, e.target.value)}
                      className="bg-slate-900 border border-slate-800 px-2 py-1 rounded text-xs text-slate-200 outline-none max-w-[120px]"
                    />
                  ))}
                </div>
              </div>

              <div className="pt-4 border-t border-slate-800">
                <button
                  onClick={async () => {
                    if (!selectedRole) {
                      setError('Please select a target job role from the cards.')
                      return
                    }
                    setIsStarting(true)
                    try {
                      // Register candidate first
                      const candRes = await axios.post(`${API_BASE}/candidate`, candidateInfo)
                      const cId = candRes.data.candidate_id
                      
                      // Start interview
                      const startRes = await axios.post(`${API_BASE}/interview/start`, {
                        candidate_id: cId,
                        target_role: selectedRole
                      })
                      
                      // Save info in localstorage for page refresh continuity
                      localStorage.setItem('screener_session', JSON.stringify({
                        sessionId: startRes.data.session_id,
                        role: selectedRole,
                        candidateName: candidateInfo.name
                      }))
                      
                      navigate(`/interview/${startRes.data.session_id}`)
                    } catch (err) {
                      console.error('Interview start error:', err.message)
                      setError(err.response?.data?.detail || 'Failed to start interview. Try again.')
                    } finally {
                      setIsStarting(false)
                    }
                  }}
                  disabled={isStarting}
                  className="w-full py-3 bg-gradient-to-r from-brandBlue to-brandPurple text-white font-bold rounded-xl flex items-center justify-center gap-2 hover:shadow-neon/30 hover:scale-[1.01] active:scale-[0.99] transition-all duration-300 disabled:opacity-55"
                >
                  {isStarting ? (
                    <span className="flex items-center gap-2">
                      <span className="h-4 w-4 border-2 border-white border-t-transparent rounded-full animate-spin"></span>
                      Initializing RAG Context...
                    </span>
                  ) : (
                    <>
                      <span>Start Adaptive Technical Screening</span>
                      <ChevronRight className="h-4 w-4" />
                    </>
                  )}
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
