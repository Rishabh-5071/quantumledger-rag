import { supabase } from '@/lib/supabase';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:5000';

// Helper function to get authorization headers
const getAuthHeaders = async () => {
  const { data: { session } } = await supabase.auth.getSession();
  if (!session) throw new Error("Not authenticated");
  
  return {
    'Content-Type': 'application/json',
    'Authorization': `Bearer ${session.access_token}`,
  };
};


// ===== HEALTH & STATS =====
export const checkHealth = async () => {
  const response = await fetch(`${API_BASE_URL}/api/health`);
  if (!response.ok) throw new Error('Health check failed');
  return response.json();
};

export const getStats = async () => {
  const response = await fetch(`${API_BASE_URL}/api/stats`);
  if (!response.ok) throw new Error('Failed to fetch stats');
  return response.json();
};

// ===== FILE UPLOAD =====
export const uploadFile = async (
  file: File,
  onProgress?: (progress: number) => void
): Promise<any> => {
  return new Promise(async (resolve, reject) => {
    try {
      const {
        data: { session },
      } = await supabase.auth.getSession();

      if (!session || !session.access_token) {
        throw new Error('Not authenticated');
      }

      const formData = new FormData();
      formData.append('file', file);

      const xhr = new XMLHttpRequest();
      xhr.open('POST', `${API_BASE_URL}/api/upload`);

      // Add this line to include the auth token!
      xhr.setRequestHeader('Authorization', `Bearer ${session.access_token}`);

      if (onProgress) {
        xhr.upload.addEventListener('progress', (e) => {
          if (e.lengthComputable) {
            const progress = (e.loaded / e.total) * 100;
            onProgress(progress);
          }
        });
      }

      xhr.addEventListener('load', () => {
        if (xhr.status === 200 || xhr.status === 201) {
          try {
            const response = JSON.parse(xhr.responseText);
            resolve(response);
          } catch (e) {
            reject(new Error('Invalid response from server'));
          }
        } else {
          reject(new Error(`Upload failed: ${xhr.statusText} (${xhr.status})`));
        }
      });

      xhr.addEventListener('error', () => reject(new Error('Network error during upload')));
      xhr.addEventListener('abort', () => reject(new Error('Upload cancelled')));

      xhr.send(formData);
    } catch (error) {
      reject(error);
    }
  });
};

// ===== RAG / CHAT =====
export const askQuestion = async (
  query: string,
  limit: number = 5,
  threshold: number = 0.3
) => {
  const headers = await getAuthHeaders(); // <-- Use the helper function
  const response = await fetch(`${API_BASE_URL}/api/rag/answer`, {
    method: 'POST',
    headers, // <-- Pass the headers
    body: JSON.stringify({ query, limit, threshold }),
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.error || 'Failed to get answer');
  }

  return response.json();
};

// ===== SEARCH =====
export const searchDocuments = async (
  query: string,
  limit: number = 10,
  threshold: number = 0.5
) => {
  const headers = await getAuthHeaders(); // <-- Use the helper function
  const response = await fetch(`${API_BASE_URL}/api/search`, {
    method: 'POST',
    headers, // <-- Pass the headers
    body: JSON.stringify({ query, limit, threshold }),
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.error || 'Search failed');
  }

  return response.json();
};

// ===== API DOCS =====
export const getAPIDocs = async () => {
  const response = await fetch(`${API_BASE_URL}/api/docs`);
  if (!response.ok) throw new Error('Failed to fetch API docs');
  return response.json();
};
