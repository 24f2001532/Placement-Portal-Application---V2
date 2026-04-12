import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '../store/auth'

const routes = [
  { path: '/', name: 'Login', component: () => import('../views/Login.vue') },
  { 
    path: '/admin', 
    name: 'AdminDashboard', 
    component: () => import('../views/AdminDashboard.vue'),
    meta: { requiresAuth: true, role: 'admin' }
  },
  { 
    path: '/company', 
    name: 'CompanyDashboard', 
    component: () => import('../views/CompanyDashboard.vue'),
    meta: { requiresAuth: true, role: 'company' }
  },
  { 
    path: '/student', 
    name: 'StudentDashboard', 
    component: () => import('../views/StudentDashboard.vue'),
    meta: { requiresAuth: true, role: 'student' }
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

router.beforeEach((to, from, next) => {
  const authStore = useAuthStore()
  if (to.meta.requiresAuth && !authStore.token) {
    next('/')
  } else if (to.meta.role && to.meta.role !== authStore.role) {
    next('/')
  } else {
    next()
  }
})

export default router
