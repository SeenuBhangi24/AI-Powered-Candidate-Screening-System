import React, { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import axios from 'axios'
import { 
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  RadialBarChart, RadialBar, Legend
} from 'recharts'
import { 
  Award, TrendingUp, ThumbsUp, AlertTriangle, BookOpen, 
  Download, RefreshCw, CheckCircle2, XCircle, ArrowLeft
} from 'lucide-react'

const API_BASE = 'http://localhost:8000/api'

export default function Report() {
  const { sessionId } = useParams()
  const navigate = useNavigate()
  
  const [report, setReport] = useState(null)
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    fetchReportSummary()
  }, [sessionId])

  const fetchReportSummary = async () => {
    setIsLoading(true)
    setError(null)
    try {
      const response = await axios.get(`${API_BASE}/interview/summary/${sessionId}`)
      setReport(response.data)
    } catch (err) {
      setError('Failed to compile evaluation report. Make sure backend is running.')
      console.error(err)
    } finally {
      setIsLoading(false)
    }
  }

  const handleDownload = () => {
    // Directly open the backend streaming endpoint to trigger download dialog
    window.open(`${API_BASE}/interview/report/download/${sessionId}`, '_blank')
  }

  if (isLoading) {
    return (
      <div className="flex-grow flex flex-col items-center justify-center min-h-[60vh]">
        <div className="h-10 w-10 border-4 border-brandBlue border-t-transparent rounded-full animate-spin mb-4"></div>
        <p className="text-slate-400 text-sm font-semibold tracking-wide">
          Compiling evaluation report with Groq LLM...
        </p>
      </div>
    )
  }

  if (error || !report) {
    return (
      <div className="max-w-md mx-auto my-12 glass-panel p-6 text-center space-y-4">
        <AlertTriangle className="h-12 w-12 text-rose-500 mx-auto" />
        <h2 className="text-lg font-bold text-white">Evaluation Error</h2>
        <p className="text-xs text-slate-400 leading-normal">{error}</p>
        <button 
          onClick={fetchReportSummary}
          className="px-4 py-2 bg-slate-900 border border-slate-800 rounded-lg text-xs font-semibold text-white flex items-center gap-1.5 mx-auto hover:bg-slate-850"
        >
          <RefreshCw className="h-3 w-3" />
          <span>Retry Compilation</span>
        </button>
      </div>
    )
  }

  // Formatting skills data for Recharts Bar Chart
  const skillChartData = report.skills_analysis.map(item => ({
    name: item.skill,
    Rating: item.rating
  }))

  // Formatting confidence for Radial Gauge
  const confidenceData = [
    {
      name: 'Confidence',
      value: report.confidence_level,
      fill: '#8B5CF6'
    }
  ]

  const getReadinessColor = (level) => {
    switch (level?.toLowerCase()) {
      case 'ready':
        return 'text-emerald-400 bg-emerald-500/10 border-emerald-500/30'
      case 'needs improvement':
        return 'text-amber-400 bg-amber-500/10 border-amber-500/30'
      default:
        return 'text-rose-400 bg-rose-500/10 border-rose-500/30'
    }
  }

  return (
    <div className="max-w-6xl mx-auto px-4 py-8 sm:px-6 lg:px-8 flex-grow space-y-8">
      {/* Top Banner Actions */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 border-b border-slate-800/80 pb-6">
        <div>
          <button 
            onClick={() => navigate('/')}
            className="flex items-center gap-1 text-slate-500 hover:text-slate-350 text-xs font-semibold transition-colors mb-2"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Back to Dashboard
          </button>
          <h1 className="text-3xl font-extrabold text-white flex items-center gap-2.5">
            <Award className="h-8 w-8 text-brandBlue" />
            Interview Screening Evaluation
          </h1>
        </div>

        <button
          onClick={handleDownload}
          className="px-5 py-3 bg-gradient-to-tr from-brandBlue to-brandPurple text-white font-bold rounded-xl flex items-center justify-center gap-2 hover:shadow-neon/20 hover:scale-[1.02] active:scale-[0.98] transition-all duration-300 self-start"
        >
          <Download className="h-4 w-4" />
          <span>Download PDF Report</span>
        </button>
      </div>

      {/* Grid Summary Row */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {/* Overall Readiness Card */}
        <div className="glass-panel p-6 flex flex-col justify-between">
          <div className="text-xs uppercase font-semibold text-slate-500 mb-2">Overall Score</div>
          <div className="flex items-baseline space-x-2">
            <span className="text-5xl font-black text-white">{report.overall_score}</span>
            <span className="text-slate-500 text-sm">/ 100</span>
          </div>
          
          <div className="mt-4">
            <span className={`inline-flex items-center px-3 py-1 rounded-full text-xs font-bold border ${getReadinessColor(report.readiness_level)}`}>
              {report.readiness_level}
            </span>
          </div>
          
          <p className="text-xs text-slate-400 mt-4 leading-normal">
            Based on RAG checks, the candidate scored {report.overall_score}% in technical concepts.
          </p>
        </div>

        {/* Confidence Gauge */}
        <div className="glass-panel p-6 flex flex-col items-center justify-between">
          <div className="text-xs uppercase font-semibold text-slate-500 self-start mb-2">Confidence Metric</div>
          <div className="h-32 w-full relative flex items-center justify-center">
            <ResponsiveContainer width="100%" height="100%">
              <RadialBarChart 
                cx="50%" 
                cy="50%" 
                innerRadius="60%" 
                outerRadius="100%" 
                barSize={12} 
                data={[{ name: 'Conf', value: report.confidence_level, fill: '#06B6D4' }]} 
                startAngle={180} 
                endAngle={0}
              >
                <RadialBar minAngle={15} background clockWise dataKey="value" />
              </RadialBarChart>
            </ResponsiveContainer>
            <div className="absolute bottom-6 flex flex-col items-center">
              <span className="text-2xl font-black text-white">{report.confidence_level}%</span>
              <span className="text-[9px] uppercase tracking-wide text-slate-500 font-bold">Confidence Rating</span>
            </div>
          </div>
        </div>

        {/* Coverage Checklist */}
        <div className="glass-panel p-6 flex flex-col justify-between">
          <div className="text-xs uppercase font-semibold text-slate-500 mb-3">Topic Coverage</div>
          <div className="space-y-2 max-h-36 overflow-y-auto pr-1">
            {report.topic_coverage.map((topic, i) => (
              <div key={i} className="flex items-center justify-between py-1 border-b border-slate-900/60 last:border-0">
                <span className="text-xs text-slate-300 font-medium">{topic.topic}</span>
                {topic.covered ? (
                  <CheckCircle2 className="h-4 w-4 text-emerald-400" />
                ) : (
                  <XCircle className="h-4 w-4 text-rose-400" />
                )}
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Main Analysis Sections */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        {/* Left: Charts and Timelines */}
        <div className="space-y-6">
          <div className="glass-panel p-6">
            <h3 className="text-sm font-bold text-white mb-4 flex items-center gap-2">
              <TrendingUp className="h-4.5 w-4.5 text-brandBlue" />
              Competency Breakdown
            </h3>
            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={skillChartData} margin={{ top: 10, right: 10, left: -25, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                  <XAxis dataKey="name" stroke="#64748B" fontSize={10} tickLine={false} />
                  <YAxis stroke="#64748B" fontSize={10} tickLine={false} domain={[0, 100]} />
                  <Tooltip 
                    contentStyle={{ backgroundColor: '#1E293B', border: '1px solid #334155', borderRadius: '8px' }}
                    labelStyle={{ color: '#F1F5F9', fontWeight: 'bold' }}
                    itemStyle={{ color: '#3B82F6' }}
                  />
                  <Bar dataKey="Rating" fill="#3B82F6" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>

        {/* Right: Textual Insights & Recommendations */}
        <div className="space-y-6">
          {/* Strengths & Weaknesses */}
          <div className="glass-panel p-6 space-y-4">
            <div>
              <h3 className="text-sm font-bold text-white mb-2 flex items-center gap-2">
                <ThumbsUp className="h-4.5 w-4.5 text-emerald-400" />
                Key Technical Strengths
              </h3>
              <ul className="space-y-1.5 list-disc pl-5 text-xs text-slate-350 leading-relaxed">
                {report.strengths.map((str, i) => (
                  <li key={i}>{str}</li>
                ))}
              </ul>
            </div>

            <div className="pt-4 border-t border-slate-800/80">
              <h3 className="text-sm font-bold text-white mb-2 flex items-center gap-2">
                <AlertTriangle className="h-4.5 w-4.5 text-rose-400" />
                Identified Technical Gaps
              </h3>
              <ul className="space-y-1.5 list-disc pl-5 text-xs text-slate-350 leading-relaxed">
                {report.weaknesses.map((weak, i) => (
                  <li key={i}>{weak}</li>
                ))}
              </ul>
            </div>
          </div>

          {/* Textbook Recommendations */}
          <div className="glass-panel p-6 bg-slate-900/40">
            <h3 className="text-sm font-bold text-white mb-3 flex items-center gap-2">
              <BookOpen className="h-4.5 w-4.5 text-brandPurple" />
              RAG Recommended Study Reading
            </h3>
            <div className="space-y-2">
              {report.learning_recommendations.map((rec, i) => (
                <div key={i} className="flex gap-2.5 p-3 rounded-lg bg-slate-950/40 border border-slate-900 text-xs text-slate-300 leading-normal">
                  <span className="font-bold text-brandPurple shrink-0">#{i+1}</span>
                  <span>{rec}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
