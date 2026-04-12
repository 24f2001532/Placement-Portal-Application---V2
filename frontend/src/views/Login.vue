<template>
  <div class="row justify-content-center mt-5">
    <div class="col-md-6">
      <div class="card shadow-sm">
        <div class="card-body p-5">
          <h2 class="text-center mb-4">Placement Portal</h2>
          
          <ul class="nav nav-tabs mb-4 justify-content-center">
            <li class="nav-item">
              <a class="nav-link" :class="{active: tab === 'login'}" @click="tab = 'login'" href="#">Login</a>
            </li>
            <li class="nav-item">
              <a class="nav-link" :class="{active: tab === 'register'}" @click="tab = 'register'" href="#">Register</a>
            </li>
          </ul>

          <form v-if="tab === 'login'" @submit.prevent="handleLogin">
            <div class="mb-3">
              <label class="form-label">Email</label>
              <input type="email" class="form-control" v-model="loginData.email" required>
            </div>
            <div class="mb-3">
              <label class="form-label">Password</label>
              <input type="password" class="form-control" v-model="loginData.password" required>
            </div>
            <div v-if="error" class="alert alert-danger">{{ error }}</div>
            <button type="submit" class="btn btn-primary w-100">Login</button>
          </form>

          <form v-if="tab === 'register'" @submit.prevent="handleRegister">
            <div class="mb-3">
              <label class="form-label">I am a...</label>
              <select class="form-select" v-model="regData.role">
                <option value="student">Student</option>
                <option value="company">Company</option>
              </select>
            </div>
            
            <div class="mb-3">
              <label class="form-label">Email</label>
              <input type="email" class="form-control" v-model="regData.email" required>
            </div>
            <div class="mb-3">
              <label class="form-label">Password</label>
              <input type="password" class="form-control" v-model="regData.password" required>
            </div>

            <div v-if="regData.role === 'student'">
              <div class="mb-3"><label>Full Name</label><input type="text" class="form-control" v-model="regData.full_name" required pattern=".{2,50}" title="Name must be between 2 and 50 characters."></div>
              <div class="mb-3"><label>Branch</label><input type="text" class="form-control" v-model="regData.branch" required></div>
              <div class="mb-3"><label>CGPA</label><input type="number" step="0.01" min="0.0" max="10.0" class="form-control" v-model="regData.cgpa" required></div>
              <div class="mb-3"><label>Graduation Year</label><input type="number" min="2020" max="2035" class="form-control" v-model="regData.graduation_year" required></div>
            </div>

            <div v-if="regData.role === 'company'">
              <div class="mb-3"><label>Company Name</label><input type="text" class="form-control" v-model="regData.company_name" required></div>
              <div class="mb-3"><label>HR Contact</label><input type="text" class="form-control" v-model="regData.hr_contact" required></div>
              <div class="mb-3"><label>Website</label><input type="url" class="form-control" v-model="regData.website"></div>
            </div>

            <div v-if="msg" class="alert alert-success">{{ msg }}</div>
            <div v-if="error" class="alert alert-danger">{{ error }}</div>
            
            <button type="submit" class="btn btn-success w-100">Register</button>
          </form>

        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useAuthStore } from '../store/auth'
import axios from 'axios'

const auth = useAuthStore()
const tab = ref('login')
const error = ref('')
const msg = ref('')

const loginData = ref({ email: '', password: '' })
const regData = ref({ role: 'student', email: '', password: '' })

const handleLogin = async () => {
  error.value = ''
  try {
    await auth.login(loginData.value.email, loginData.value.password)
  } catch (err) {
    error.value = err
  }
}

const handleRegister = async () => {
  error.value = ''
  msg.value = ''
  try {
    await axios.post('http://localhost:5002/api/auth/register', regData.value)
    msg.value = 'Registration successful! You can now login.'
    if(regData.value.role === 'company') {
      msg.value += ' Account pending admin approval.'
    }
  } catch (err) {
    error.value = err.response?.data?.message || 'Registration failed'
  }
}
</script>
