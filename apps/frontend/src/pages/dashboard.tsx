import { useEffect, useState } from 'react';
import Head from 'next/head';
import { useRouter } from 'next/router';
import { isAuthenticated, extractTokenFromHash, storeToken } from '@/lib/auth';
import { api, uploadToS3, Document } from '@/lib/api';

type UploadState = 'idle' | 'presigning' | 'uploading' | 'polling' | 'processed' | 'error';

export default function Dashboard() {
  const router = useRouter();
  const [mounted, setMounted] = useState(false);
  const [uploadState, setUploadState] = useState<UploadState>('idle');
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [document, setDocument] = useState<Document | null>(null);
  const [error, setError] = useState<string>('');
  const [formData, setFormData] = useState({
    vendor: '',
    date: '',
    total: '',
    lineItems: [] as any[],
  });

  useEffect(() => {
    setMounted(true);
    
    // Handle Cognito redirect with token
    const token = extractTokenFromHash();
    if (token) {
      storeToken(token);
      // Clean up URL hash
      window.history.replaceState({}, '', window.location.pathname);
    }

    // Check authentication
    if (!isAuthenticated()) {
      router.push('/login');
    }
  }, [router]);

  const handleFileSelect = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;

    const allowedTypes = process.env.NEXT_PUBLIC_ALLOWED_TYPES?.split(',') || [];
    if (!allowedTypes.includes(file.type)) {
      setError('Only PDF and CSV files are allowed');
      return;
    }

    setSelectedFile(file);
    setError('');
  };

  const handleUpload = async () => {
    if (!selectedFile) return;

    try {
      setUploadState('presigning');
      setError('');

      // Get presigned URL
      const presignResponse = await api.presignUpload(selectedFile.name, selectedFile.type);

      setUploadState('uploading');

      // Upload to S3
      await uploadToS3(presignResponse.uploadUrl, selectedFile);

      setUploadState('polling');

      // Start polling for processing completion
      const pollDocument = async () => {
        try {
          const doc = await api.getDocument(presignResponse.documentId);
          setDocument(doc);

          if (doc.status === 'processed') {
            setUploadState('processed');
            if (doc.extracted_json) {
              setFormData({
                vendor: doc.extracted_json.vendor || '',
                date: doc.extracted_json.date || '',
                total: doc.extracted_json.total?.toString() || '',
                lineItems: doc.extracted_json.lineItems || [],
              });
            }
          } else if (doc.status === 'error') {
            setUploadState('error');
            setError(doc.error || 'Processing failed');
          } else {
            // Continue polling
            setTimeout(pollDocument, 4000);
          }
        } catch (err) {
          console.error('Polling error:', err);
          setTimeout(pollDocument, 4000);
        }
      };

      pollDocument();
    } catch (err) {
      setUploadState('error');
      setError(err instanceof Error ? err.message : 'Upload failed');
    }
  };

  const handleSave = async () => {
    if (!document) return;

    try {
      await api.updateDocument(document.id, {
        vendor: formData.vendor,
        date: formData.date,
        total: parseFloat(formData.total) || null,
        lineItems: formData.lineItems,
        status: 'ready_to_sync',
      });
      alert('Document updated successfully');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Save failed');
    }
  };

  const handleApprove = async () => {
    if (!document) return;

    try {
      await api.approveDocument(document.id);
      alert('Document approved for QuickBooks sync');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Approval failed');
    }
  };

  const resetUpload = () => {
    setUploadState('idle');
    setSelectedFile(null);
    setDocument(null);
    setError('');
    setFormData({ vendor: '', date: '', total: '', lineItems: [] });
  };

  if (!mounted || !isAuthenticated()) {
    return <div>Loading...</div>;
  }

  return (
    <>
      <Head>
        <title>Dashboard - Construction Conversions</title>
      </Head>

      <div className="max-w-4xl mx-auto py-8 px-4 sm:px-6 lg:px-8">
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900">Document Processing Dashboard</h1>
          <p className="mt-2 text-gray-600">Upload and process your construction documents</p>
        </div>

        {/* Upload Section */}
        <div className="bg-white shadow rounded-lg p-6 mb-8">
          <h2 className="text-xl font-semibold text-gray-900 mb-4">Upload Document</h2>
          
          {uploadState === 'idle' && (
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Select File (PDF or CSV)
                </label>
                <input
                  type="file"
                  accept=".pdf,.csv"
                  onChange={handleFileSelect}
                  className="block w-full text-sm text-gray-500 file:mr-4 file:py-2 file:px-4 file:rounded-full file:border-0 file:text-sm file:font-semibold file:bg-blue-50 file:text-blue-700 hover:file:bg-blue-100"
                />
              </div>
              
              {selectedFile && (
                <div className="flex items-center justify-between p-3 bg-gray-50 rounded">
                  <span className="text-sm text-gray-700">{selectedFile.name}</span>
                  <button
                    onClick={handleUpload}
                    className="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded text-sm font-medium"
                  >
                    Upload & Process
                  </button>
                </div>
              )}
            </div>
          )}

          {uploadState !== 'idle' && (
            <div className="space-y-4">
              <div className="flex items-center space-x-3">
                <div className="flex-shrink-0">
                  {uploadState === 'processed' ? (
                    <div className="w-8 h-8 bg-green-100 rounded-full flex items-center justify-center">
                      <svg className="w-5 h-5 text-green-600" fill="currentColor" viewBox="0 0 20 20">
                        <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
                      </svg>
                    </div>
                  ) : uploadState === 'error' ? (
                    <div className="w-8 h-8 bg-red-100 rounded-full flex items-center justify-center">
                      <svg className="w-5 h-5 text-red-600" fill="currentColor" viewBox="0 0 20 20">
                        <path fillRule="evenodd" d="M4.293 4.293a1 1 0 011.414 0L10 8.586l4.293-4.293a1 1 0 111.414 1.414L11.414 10l4.293 4.293a1 1 0 01-1.414 1.414L10 11.414l-4.293 4.293a1 1 0 01-1.414-1.414L8.586 10 4.293 5.707a1 1 0 010-1.414z" clipRule="evenodd" />
                      </svg>
                    </div>
                  ) : (
                    <div className="w-8 h-8 bg-blue-100 rounded-full flex items-center justify-center">
                      <div className="w-4 h-4 border-2 border-blue-600 border-t-transparent rounded-full animate-spin"></div>
                    </div>
                  )}
                </div>
                <div>
                  <p className="text-sm font-medium text-gray-900">
                    {uploadState === 'presigning' && 'Getting upload URL...'}
                    {uploadState === 'uploading' && 'Uploading file...'}
                    {uploadState === 'polling' && 'Processing document...'}
                    {uploadState === 'processed' && 'Document processed successfully!'}
                    {uploadState === 'error' && 'Processing failed'}
                  </p>
                  {document && (
                    <p className="text-xs text-gray-500">Status: {document.status}</p>
                  )}
                </div>
              </div>

              {(uploadState === 'processed' || uploadState === 'error') && (
                <button
                  onClick={resetUpload}
                  className="text-blue-600 hover:text-blue-700 text-sm font-medium"
                >
                  Upload Another Document
                </button>
              )}
            </div>
          )}

          {error && (
            <div className="mt-4 p-3 bg-red-50 border border-red-200 rounded">
              <p className="text-sm text-red-600">{error}</p>
            </div>
          )}
        </div>

        {/* Review Section */}
        {uploadState === 'processed' && document && (
          <div className="bg-white shadow rounded-lg p-6">
            <h2 className="text-xl font-semibold text-gray-900 mb-4">Review & Edit</h2>
            
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Vendor</label>
                  <input
                    type="text"
                    value={formData.vendor}
                    onChange={(e) => setFormData({ ...formData, vendor: e.target.value })}
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Date</label>
                  <input
                    type="date"
                    value={formData.date}
                    onChange={(e) => setFormData({ ...formData, date: e.target.value })}
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Total</label>
                  <input
                    type="number"
                    step="0.01"
                    value={formData.total}
                    onChange={(e) => setFormData({ ...formData, total: e.target.value })}
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                </div>
              </div>
              
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Raw Text (Read-only)</label>
                <textarea
                  value={document.extracted_json?.rawText || ''}
                  readOnly
                  rows={8}
                  className="w-full px-3 py-2 border border-gray-300 rounded-md bg-gray-50 text-sm"
                />
              </div>
            </div>
            
            <div className="mt-6 flex space-x-4">
              <button
                onClick={handleSave}
                className="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded font-medium"
              >
                Save Changes
              </button>
              <button
                onClick={handleApprove}
                className="bg-green-600 hover:bg-green-700 text-white px-4 py-2 rounded font-medium"
              >
                Approve for QuickBooks
              </button>
            </div>
          </div>
        )}
      </div>
    </>
  );
}