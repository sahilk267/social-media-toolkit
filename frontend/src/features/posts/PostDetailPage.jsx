import { useEffect } from 'react'
import { useParams, Link, useNavigate } from 'react-router-dom'
import usePostStore from '@/stores/usePostStore'
import { ArrowLeft, Loader2 } from 'lucide-react'
import { formatDate } from '@/lib/utils'

function PostDetailPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const { currentPost, fetchPost, deletePost, publishPost, isLoading } = usePostStore()

  useEffect(() => {
    if (id) {
      fetchPost(id)
    }
  }, [id, fetchPost])

  const handleDelete = async () => {
    if (window.confirm('Are you sure you want to delete this post?')) {
      const result = await deletePost(id)
      if (result.success) {
        navigate('/posts')
      }
    }
  }

  const handlePublish = async () => {
    const result = await publishPost(id)
    if (result.success) {
      fetchPost(id) // Refresh post data
    }
  }

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <Loader2 className="animate-spin h-12 w-12 text-primary" />
      </div>
    )
  }

  if (!currentPost) {
    return (
      <div className="text-center py-12">
        <p className="text-gray-500">Post not found</p>
        <Link to="/posts" className="mt-4 text-primary hover:text-primary/80">
          Back to posts
        </Link>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <Link
          to="/posts"
          className="inline-flex items-center text-sm text-gray-500 hover:text-gray-700"
        >
          <ArrowLeft className="h-4 w-4 mr-2" />
          Back to posts
        </Link>
        <div className="flex space-x-3">
          <Link
            to={`/posts/${id}/edit`}
            className="inline-flex items-center px-4 py-2 border border-gray-300 shadow-sm text-sm font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50"
          >
            Edit
          </Link>
          {currentPost.status === 'draft' && (
            <button
              onClick={handlePublish}
              className="inline-flex items-center px-4 py-2 border border-transparent shadow-sm text-sm font-medium rounded-md text-white bg-primary hover:bg-primary/90"
            >
              Publish Now
            </button>
          )}
          <button
            onClick={handleDelete}
            className="inline-flex items-center px-4 py-2 border border-transparent shadow-sm text-sm font-medium rounded-md text-white bg-red-600 hover:bg-red-700"
          >
            Delete
          </button>
        </div>
      </div>

      <div className="bg-white shadow rounded-lg">
        <div className="px-4 py-5 sm:p-6">
          <h1 className="text-2xl font-bold text-gray-900 mb-4">{currentPost.title}</h1>
          
          <div className="mb-4">
            <span
              className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${
                currentPost.status === 'published'
                  ? 'bg-green-100 text-green-800'
                  : currentPost.status === 'scheduled'
                  ? 'bg-yellow-100 text-yellow-800'
                  : currentPost.status === 'failed'
                  ? 'bg-red-100 text-red-800'
                  : 'bg-gray-100 text-gray-800'
              }`}
            >
              {currentPost.status}
            </span>
          </div>

          <div className="prose max-w-none mb-6">
            <p className="text-gray-700 whitespace-pre-wrap">{currentPost.content}</p>
          </div>

          <div className="border-t border-gray-200 pt-4 space-y-2">
            {currentPost.platforms && (
              <div>
                <span className="text-sm font-medium text-gray-500">Platforms: </span>
                <span className="text-sm text-gray-900">
                  {currentPost.platforms.join(', ')}
                </span>
              </div>
            )}
            {currentPost.created_at && (
              <div>
                <span className="text-sm font-medium text-gray-500">Created: </span>
                <span className="text-sm text-gray-900">
                  {formatDate(currentPost.created_at)}
                </span>
              </div>
            )}
            {currentPost.scheduled_at && (
              <div>
                <span className="text-sm font-medium text-gray-500">Scheduled: </span>
                <span className="text-sm text-gray-900">
                  {formatDate(currentPost.scheduled_at)}
                </span>
              </div>
            )}
            {currentPost.published_at && (
              <div>
                <span className="text-sm font-medium text-gray-500">Published: </span>
                <span className="text-sm text-gray-900">
                  {formatDate(currentPost.published_at)}
                </span>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}

export default PostDetailPage



