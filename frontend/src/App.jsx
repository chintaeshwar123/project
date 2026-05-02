import { useEffect, useMemo, useState } from 'react'
import Chat from './components/Chat'
import Login from './components/Login'
import FolderSelector from './components/FolderSelector'

function App() {
  const initialState = (() => {
    const hash = window.location.hash.replace(/^#/, '')
    const params = new URLSearchParams(hash)
    const accessToken = params.get('access_token') || localStorage.getItem('drive_access_token')
    const folderId = localStorage.getItem('drive_selected_folder')

    if (params.get('access_token')) {
      localStorage.setItem('drive_access_token', params.get('access_token'))
    }

    return {
      token: accessToken,
      folderId,
    }
  })()
  const [token, setToken] = useState(initialState.token)
  const [selectedFolderId, setSelectedFolderId] = useState(initialState.folderId)

  useEffect(() => {
    if (window.location.hash.includes('access_token=')) {
      window.history.replaceState({}, document.title, '/')
    }
  }, [])

  const stage = useMemo(() => {
    if (!token) return 'login'
    if (!selectedFolderId) return 'folder'
    return 'chat'
  }, [token, selectedFolderId])

  const handleFolderSelected = (folderId) => {
    localStorage.setItem('drive_selected_folder', folderId)
    setSelectedFolderId(folderId)
  }

  const resetSession = () => {
    localStorage.removeItem('drive_access_token')
    localStorage.removeItem('drive_selected_folder')
    setToken(null)
    setSelectedFolderId(null)
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-indigo-50 to-purple-50 flex items-center justify-center p-4">
      <div className="w-full max-w-4xl bg-white/80 backdrop-blur-xl shadow-2xl rounded-3xl overflow-hidden border border-white/20">
        <header className="p-6 bg-white/50 border-b border-gray-100 flex justify-between items-center">
          <div className="flex items-center space-x-3">
            <div className="w-10 h-10 rounded-full bg-gradient-to-tr from-indigo-500 to-purple-500 flex items-center justify-center text-white font-bold text-xl shadow-lg">
              AI
            </div>
            <h1 className="text-2xl font-black text-gray-800 tracking-tight">DriveSense</h1>
          </div>
          {stage !== 'login' && (
            <button
              onClick={resetSession}
              className="text-sm font-medium text-indigo-600 hover:text-indigo-700"
            >
              Disconnect
            </button>
          )}
        </header>

        <main className="p-8 min-h-[600px] flex flex-col">
          {stage === 'login' && <Login />}
          {stage === 'folder' && <FolderSelector token={token} onSelectFolder={handleFolderSelected} />}
          {stage === 'chat' && <Chat />}
        </main>
      </div>
    </div>
  )
}

export default App
