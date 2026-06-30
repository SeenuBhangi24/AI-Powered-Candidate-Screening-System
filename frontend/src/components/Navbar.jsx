import React from 'react'
import { Link } from 'react-router-dom'
import { Terminal, Shield } from 'lucide-react'

export default function Navbar() {
  return (
    <header className="sticky top-0 z-50 backdrop-blur-md bg-darkBg/60 border-b border-slate-800/80">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
        <Link to="/" className="flex items-center space-x-2 group">
          <div className="p-2 bg-gradient-to-tr from-brandBlue to-brandPurple rounded-lg group-hover:shadow-neon/50 transition-all duration-300">
            <Terminal className="h-5 w-5 text-white" />
          </div>
          <span className="font-display font-bold text-lg text-white group-hover:text-glow-blue transition-all duration-300">
            PG-AGI <span className="text-brandBlue font-light">Screener</span>
          </span>
        </Link>
        
        <div className="flex items-center space-x-4">
          <div className="hidden sm:flex items-center space-x-1.5 text-xs text-slate-400 bg-slate-900/80 px-3 py-1.5 rounded-full border border-slate-800">
            <Shield className="h-3.5 w-3.5 text-brandCyan" />
            <span>Secure Enterprise Mode</span>
          </div>
        </div>
      </div>
    </header>
  )
}
