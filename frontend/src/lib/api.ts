import { supabase } from './supabase'

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:5000'

async function getAuthHeaders() {
  const { data: { session } } = await supabase.auth.getSession()
  
  if (!session?.access_token) {
    throw new Error('Not authenticated')
  }

  return {
    'Authorization': `Bearer ${session.access_token}`,
    'Content-Type': 'application/json'
  }
}

export async function uploadFile(file: File, onProgress) {
  const formData = new FormData()
  formData.append('file', file)

  // Get the latest session token
  const { data: { session } } = await supabase.auth.getSession()
  
  // Add Authorization header with the bearer token
  const xhr = new XMLHttpRequest()
  xhr.open('POST', `${API_URL}/api/upload`)
  xhr.setRequestHeader('Authorization', `Bearer ${session.access_token}`)

  xhr.upload.onprogress = (event) => {
    if (event.lengthComputable) {
      const percentComplete = (event.loaded / event.total) * 100
      onProgress(percentComplete)
    }
  }

  return new Promise((resolve, reject) => {
    xhr.onload = () => {
      if (xhr.status >= 200 && xhr.status < 300) {
        resolve(JSON.parse(xhr.response))
      } else {
        reject(new Error('Upload failed'))
      }
    }

    xhr.onerror = () => {
      reject(new Error('Upload failed'))
    }

    xhr.send(formData)
  })
}

export async function searchDocuments(query: string, limit = 10, threshold = 0.5) {
  const headers = await getAuthHeaders()

  const response = await fetch(`${API_URL}/api/search`, {
    method: 'POST',
    headers,
    body: JSON.stringify({ query, limit, threshold })
  })

  if (!response.ok) {
    const error = await response.json()
    throw new Error(error.error || 'Search failed')
  }

  return response.json()
}

export async function getRagAnswer(query: string, limit = 5, threshold = 0.3) {
  const headers = await getAuthHeaders()

  const response = await fetch(`${API_URL}/api/rag/answer`, {
    method: 'POST',
    headers,
    body: JSON.stringify({ query, limit, threshold })
  })

  if (!response.ok) {
    const error = await response.json()
    throw new Error(error.error || 'Failed to get answer')
  }

  return response.json()
}

export async function getUserFiles() {
  const headers = await getAuthHeaders()

  const response = await fetch(`${API_URL}/api/search/files`, {
    method: 'GET',
    headers
  })

  if (!response.ok) {
    const error = await response.json()
    throw new Error(error.error || 'Failed to fetch files')
  }

  return response.json()
}
