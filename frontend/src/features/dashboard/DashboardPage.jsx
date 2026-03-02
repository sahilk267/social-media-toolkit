import { useEffect } from 'react'
import usePostStore from '@/stores/usePostStore'
import { FileText, Calendar, CheckCircle, XCircle } from 'lucide-react'
import { Link } from 'react-router-dom'

function DashboardPage() {
  const { posts, fetchPosts, isLoading } = usePostStore()

  useEffect(() => {
    fetchPosts(1, 5) // Fetch latest 5 posts
  }, [fetchPosts])

  const stats = [
    {
      name: 'Total Posts',
      value: posts.length,
      icon: FileText,
      color: 'bg-blue-500',
    },
    {
      name: 'Scheduled',
      value: posts.filter((p) => p.status === 'scheduled').length,
      icon: Calendar,
      color: 'bg-yellow-500',
    },
    {
      name: 'Published',
      value: posts.filter((p) => p.status === 'published').length,
      icon: CheckCircle,
      color: 'bg-green-500',
    },
    {
      name: 'Failed',
      value: posts.filter((p) => p.status === 'failed').length,
      icon: XCircle,
      color: 'bg-red-500',
    },
  ]

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary"></div>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>
        <p className="mt-1 text-sm text-gray-500">
          Welcome back! Here's an overview of your account.
        </p>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4">
        {stats.map((stat) => {
          const Icon = stat.icon
          return (
            <div
              key={stat.name}
              className="bg-white overflow-hidden shadow rounded-lg"
            >
              <div className="p-5">
                <div className="flex items-center">
                  <div className={`${stat.color} p-3 rounded-md`}>
                    <Icon className="h-6 w-6 text-white" />
                  </div>
                  <div className="ml-5 w-0 flex-1">
                    <dl>
                      <dt className="text-sm font-medium text-gray-500 truncate">
                        {stat.name}
                      </dt>
                      <dd className="text-lg font-semibold text-gray-900">
                        {stat.value}
                      </dd>
                    </dl>
                  </div>
                </div>
              </div>
            </div>
          )
        })}
      </div>

      {/* Recent Posts */}
      <div className="bg-white shadow rounded-lg">
        <div className="px-4 py-5 sm:p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-medium text-gray-900">Recent Posts</h2>
            <Link
              to="/posts"
              className="text-sm font-medium text-primary hover:text-primary/80"
            >
              View all
            </Link>
          </div>
          {posts.length === 0 ? (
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
                  Create Post
                </Link>
              </div>
            </div>
          ) : (
            <div className="flow-root">
              <ul className="-my-5 divide-y divide-gray-200">
                {posts.map((post) => (
                  <li key={post.id} className="py-5">
                    <div className="flex items-center space-x-4">
                      <div className="flex-shrink-0">
                        <div className="h-10 w-10 rounded-full bg-primary flex items-center justify-center">
                          <FileText className="h-5 w-5 text-white" />
                        </div>
                      </div>
                      <div className="flex-1 min-w-0">
                        <Link
                          to={`/posts/${post.id}`}
                          className="text-sm font-medium text-gray-900 hover:text-primary"
                        >
                          {post.title}
                        </Link>
                        <p className="text-sm text-gray-500 truncate">{post.content}</p>
                      </div>
                      <div>
                        <span
                          className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${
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
                    </div>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

export default DashboardPage



