import { useState, useEffect, useCallback } from 'react'

const PRESET_FOLDER_URL = 'https://drive.google.com/drive/folders/1N2lFhfmSop-QesEOJ14E-77_RufH1aHE'

export default function FolderSelector({ token, onSelectFolder }) {
  const [folders, setFolders] = useState([])
  const [folderInput, setFolderInput] = useState(PRESET_FOLDER_URL)
  const [loading, setLoading] = useState(true)
  const [indexing, setIndexing] = useState(false)
  const [error, setError] = useState(null)

  const parseFolderId = (value) => {
    const trimmed = value.trim()
    const fromUrl = trimmed.match(/\/folders\/([a-zA-Z0-9_-]+)/)
    return fromUrl ? fromUrl[1] : trimmed
  }

  const fetchFolders = useCallback(async () => {
    try {
      const response = await fetch('http://localhost:8000/drive/folders', {
        headers: { 'Authorization': `Bearer ${token}` }
      })
      if (!response.ok) throw new Error("Failed to fetch folders")
      const data = await response.json()
      setFolders(data.folders || [])
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [token])

  useEffect(() => {
    const timer = setTimeout(() => {
      fetchFolders()
    }, 0)
    return () => clearTimeout(timer)
  }, [fetchFolders])

  const handleSelect = async (folder) => {
    setIndexing(true)
    setError(null)
    try {
      const response = await fetch('http://localhost:8000/drive/index', {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({ folder_id: folder.id })
      })
      
      if (!response.ok) {
        const errData = await response.json()
        throw new Error(errData.detail || "Failed to index folder")
      }
      
      onSelectFolder(folder.id)
    } catch (err) {
      setError(err.message)
      setIndexing(false)
    }
  }

  const handleManualFolderSubmit = async (e) => {
    e.preventDefault()
    const folderId = parseFolderId(folderInput)
    if (!folderId) {
      setError('Please provide a valid Google Drive folder URL or folder ID.')
      return
    }
    await handleSelect({ id: folderId })
  }

  const handlePresetFolder = async () => {
    const folderId = parseFolderId(PRESET_FOLDER_URL)
    await handleSelect({ id: folderId })
  }

  if (loading) return (
    <div className="flex-1 flex items-center justify-center">
      <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-indigo-600"></div>
    </div>
  )

  if (indexing) return (
    <div className="flex-1 flex flex-col items-center justify-center space-y-6">
      <div className="animate-spin rounded-full h-16 w-16 border-t-2 border-b-2 border-indigo-600"></div>
      <h3 className="text-2xl font-bold text-gray-800 animate-pulse">Indexing your documents...</h3>
      <p className="text-gray-500">This might take a moment depending on the folder size.</p>
    </div>
  )

  return (
    <div className="flex flex-col h-full space-y-6 animate-fade-in">
      <div className="space-y-2">
        <h2 className="text-3xl font-bold text-gray-900">Select a Workspace</h2>
        <p className="text-gray-500">Choose a folder containing the documents you want to chat with.</p>
      </div>

      {error && (
        <div className="bg-red-50 text-red-600 p-4 rounded-xl text-sm font-medium border border-red-100">
          {error}
        </div>
      )}

      <form onSubmit={handleManualFolderSubmit} className="bg-white border border-gray-200 rounded-xl p-4">
        <p className="text-sm font-semibold text-gray-700 mb-2">Or paste a Google Drive folder link</p>
        <div className="flex gap-2">
          <input
            type="text"
            value={folderInput}
            onChange={(e) => setFolderInput(e.target.value)}
            placeholder="https://drive.google.com/drive/folders/..."
            className="flex-1 px-4 py-2 border border-gray-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500"
          />
          <button
            type="submit"
            className="px-4 py-2 bg-indigo-600 text-white rounded-lg hover:bg-indigo-700"
          >
            Connect
          </button>
        </div>
        <button
          type="button"
          onClick={handlePresetFolder}
          className="mt-3 px-4 py-2 border border-indigo-200 text-indigo-700 rounded-lg hover:bg-indigo-50"
        >
          Connect to provided Stocks folder
        </button>
      </form>

      <div className="flex-1 overflow-y-auto pr-2 custom-scrollbar">
        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-4">
          {folders.length === 0 ? (
            <div className="col-span-full py-12 text-center text-gray-500 border-2 border-dashed border-gray-200 rounded-2xl">
              No folders found in your Google Drive.
            </div>
          ) : (
            folders.map(folder => (
              <button
                key={folder.id}
                onClick={() => handleSelect(folder)}
                className="group flex flex-col items-start p-6 bg-white border border-gray-100 rounded-2xl shadow-sm hover:shadow-md hover:border-indigo-200 transition-all text-left focus:outline-none focus:ring-2 focus:ring-indigo-500"
              >
                <svg className="w-10 h-10 text-indigo-400 group-hover:text-indigo-600 mb-4 transition-colors" fill="currentColor" viewBox="0 0 20 20">
                  <path d="M2 6a2 2 0 012-2h5l2 2h5a2 2 0 012 2v6a2 2 0 01-2 2H4a2 2 0 01-2-2V6z" />
                </svg>
                <span className="font-semibold text-gray-800 line-clamp-2 w-full">{folder.name}</span>
              </button>
            ))
          )}
        </div>
      </div>
    </div>
  )
}
