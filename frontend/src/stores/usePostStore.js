import { create } from 'zustand'
import api from '@/lib/api'

const usePostStore = create((set, get) => ({
  posts: [],
  currentPost: null,
  isLoading: false,
  error: null,
  pagination: {
    page: 1,
    pageSize: 20,
    total: 0,
  },

  // Fetch posts
  fetchPosts: async (page = 1, pageSize = 20) => {
    set({ isLoading: true, error: null })
    try {
      const response = await api.get('/posts', {
        params: { page, page_size: pageSize },
      })
      set({
        posts: response.data.items,
        pagination: {
          page: response.data.page,
          pageSize: response.data.page_size,
          total: response.data.total,
        },
        isLoading: false,
      })
    } catch (error) {
      set({
        error: error.response?.data?.detail || 'Failed to fetch posts',
        isLoading: false,
      })
    }
  },

  // Fetch single post
  fetchPost: async (postId) => {
    set({ isLoading: true, error: null })
    try {
      const response = await api.get(`/posts/${postId}`)
      set({
        currentPost: response.data,
        isLoading: false,
      })
    } catch (error) {
      set({
        error: error.response?.data?.detail || 'Failed to fetch post',
        isLoading: false,
      })
    }
  },

  // Create post
  createPost: async (postData) => {
    set({ isLoading: true, error: null })
    try {
      const response = await api.post('/posts', postData)
      set((state) => ({
        posts: [response.data, ...state.posts],
        isLoading: false,
      }))
      return { success: true, data: response.data }
    } catch (error) {
      const errorMessage = error.response?.data?.detail || 'Failed to create post'
      set({
        error: errorMessage,
        isLoading: false,
      })
      return { success: false, error: errorMessage }
    }
  },

  // Update post
  updatePost: async (postId, postData) => {
    set({ isLoading: true, error: null })
    try {
      const response = await api.patch(`/posts/${postId}`, postData)
      set((state) => ({
        posts: state.posts.map((post) =>
          post.id === postId ? response.data : post
        ),
        currentPost: response.data,
        isLoading: false,
      }))
      return { success: true, data: response.data }
    } catch (error) {
      const errorMessage = error.response?.data?.detail || 'Failed to update post'
      set({
        error: errorMessage,
        isLoading: false,
      })
      return { success: false, error: errorMessage }
    }
  },

  // Delete post
  deletePost: async (postId) => {
    set({ isLoading: true, error: null })
    try {
      await api.delete(`/posts/${postId}`)
      set((state) => ({
        posts: state.posts.filter((post) => post.id !== postId),
        currentPost: state.currentPost?.id === postId ? null : state.currentPost,
        isLoading: false,
      }))
      return { success: true }
    } catch (error) {
      const errorMessage = error.response?.data?.detail || 'Failed to delete post'
      set({
        error: errorMessage,
        isLoading: false,
      })
      return { success: false, error: errorMessage }
    }
  },

  // Publish post
  publishPost: async (postId) => {
    set({ isLoading: true, error: null })
    try {
      await api.post(`/posts/${postId}/publish`)
      await get().fetchPost(postId) // Refresh post data
      return { success: true }
    } catch (error) {
      const errorMessage = error.response?.data?.detail || 'Failed to publish post'
      set({
        error: errorMessage,
        isLoading: false,
      })
      return { success: false, error: errorMessage }
    }
  },

  // Schedule post
  schedulePost: async (postId, scheduledAt) => {
    set({ isLoading: true, error: null })
    try {
      const response = await api.post(`/posts/${postId}/schedule`, null, {
        params: { when: scheduledAt },
      })
      await get().fetchPost(postId)
      return { success: true, data: response.data }
    } catch (error) {
      const errorMessage = error.response?.data?.detail || 'Failed to schedule post'
      set({
        error: errorMessage,
        isLoading: false,
      })
      return { success: false, error: errorMessage }
    }
  },
}))

export default usePostStore



