import { defineStore } from 'pinia'
import axios from 'axios'
import router from '../router'

export const useAuthStore = defineStore('auth', {
  state: () => ({
    token: localStorage.getItem('token') || null,
    role: localStorage.getItem('role') || null,
  }),
  actions: {
    async login(email, password) {
      try {
        const response = await axios.post('http://localhost:5002/api/auth/login', { email, password })
        this.token = response.data.access_token
        this.role = response.data.role
        localStorage.setItem('token', this.token)
        localStorage.setItem('role', this.role)
        
        axios.defaults.headers.common['Authorization'] = `Bearer ${this.token}`
        
        if (this.role === 'admin') router.push('/admin')
        else if (this.role === 'company') router.push('/company')
        else if (this.role === 'student') router.push('/student')
      } catch (error) {
        throw error.response?.data?.message || 'Login failed'
      }
    },
    logout() {
      this.token = null
      this.role = null
      localStorage.removeItem('token')
      localStorage.removeItem('role')
      delete axios.defaults.headers.common['Authorization']
      router.push('/')
    }
  }
})
