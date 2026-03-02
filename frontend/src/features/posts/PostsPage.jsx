import { useEffect } from 'react'
import { Link } from 'react-router-dom'
import usePostStore from '@/stores/usePostStore'
import { Plus, FileText, Calendar, CheckCircle, XCircle } from 'lucide-react'
import { formatDate } from '@/lib/utils'

function PostsPage() {
  const { posts, fetchPosts, isLoading, pagination } = usePostStore()

  useEffect(() => {
    fetchPosts(1, 20)
  }, [fetchPosts])

  const getStatusIcon = (status) => {
    switch (status) {
      case 'published':
        return <CheckCircle className="h-5 w-5 text-green-500" />
      case 'scheduled':
        return <Calendar className="h-5 w-5 text-yellow-500" />
      case 'failed':
        return <XCircle className="h-5 w-5 text-red-500" />
      default:
        return <FileText className="h-5 w-5 text-gray-500" />
    }
  }

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary"></div>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Posts</h1>
          <p className="mt-1 text-sm text-gray-500">
            Manage and schedule your social media posts
          </p>
        </div>
        <Link
          to="/posts/new"
          className="inline-flex items-center px-4 py-2 border border-transparent shadow-sm text-sm font-medium rounded-md text-white bg-primary hover:bg-primary/90"
        >
          <Plus className="h-5 w-5 mr-2" />
          Create Post
        </Link>
      </div>

      {posts.length === 0 ? (
        <div className="bg-white shadow rounded-lg">
          <div className="text-center py-12">
            <FileText className="mx-auto h-12 w-12 text-gray-400" />
            <h3 className="mt-2 text-sm font-medium text-gray-900">No posts</h3>
            <p className="mt-1 text-sm text-gray-500">
              Get started by creating a new post.
            </p>
            <div className="mt-6">
              <Link
                to="/posts/new"
                className="inline-flex items-center px-4 py-2 border border-transparent shadow-sm text-sm font-medium rounded-md text-white bg-primary hover:bg-primary/90"
              >
                <Plus className="h-5 w-5 mr-2" />
                Create Post
              </Link>
            </div>
          </div>
        </div>
      ) : (
        <div className="bg-white shadow rounded-lg overflow-hidden">
          <ul className="divide-y divide-gray-200">
            {posts.map((post) => (
              <li key={post.id}>
                <Link
                  to={`/posts/${post.id}`}
                  className="block hover:bg-gray-50 transition-colors"
                >
                  <div className="px-4 py-4 sm:px-6">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center">
                        <div className="flex-shrink-0">{getStatusIcon(post.status)}</div>
                        <div className="ml-4">
                          <div className="flex items-center">
                            <p className="text-sm font-medium text-gray-900">
                              {post.title}
                            </p>
                            <span
                              className={`ml-3 inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${
                                post.status === 'published'
                                  ? 'bg-green-100 text-green-800'
                                  : post.status === 'scheduled'
                                  ? 'bg-yellow-100 text-yellow-800'
                                  : post.status === 'failed'
                                  ? 'bg-red-100 text-red-800'
                                  : 'bg-gray-100 text-gray-800'
                              }`}
                            >
                              {post.status}
                            </span>
                          </div>
                          <div className="mt-2 flex items-center text-sm text-gray-500">
                            <p className="truncate">{post.content}</p>
                          </div>
                          <div className="mt-2 flex items-center text-xs text-gray-400">
                            {post.platforms && (
                              <span className="mr-4">
                                Platforms: {post.platforms.join(', ')}
                              </span>
                            )}
                            {post.created_at && (
                              <span>Created: {formatDate(post.created_at)}</span>
                            )}
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>
                </Link>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  )
}

export default PostsPage



