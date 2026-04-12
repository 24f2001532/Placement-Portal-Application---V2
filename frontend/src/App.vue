<template>
  <div>
    <nav class="navbar navbar-expand-lg navbar-dark mb-4" v-if="auth.token">
      <div class="container">
        <a class="navbar-brand" href="#">Placement Portal</a>
        <button class="navbar-toggler" type="button" data-bs-toggle="collapse" data-bs-target="#navbarNav">
          <span class="navbar-toggler-icon"></span>
        </button>
        <div class="collapse navbar-collapse" id="navbarNav">
          <ul class="navbar-nav me-auto">
            <li class="nav-item" v-if="auth.role === 'admin'">
              <router-link class="nav-link" to="/admin">Dashboard</router-link>
            </li>
            <li class="nav-item" v-if="auth.role === 'company'">
              <router-link class="nav-link" to="/company">Company Hub</router-link>
            </li>
            <li class="nav-item" v-if="auth.role === 'student'">
              <router-link class="nav-link" to="/student">Student Center</router-link>
            </li>
          </ul>
          <div class="d-flex">
            <button class="btn btn-outline-light" @click="auth.logout">Logout</button>
          </div>
        </div>
      </div>
    </nav>
    <div class="container">
      <router-view></router-view>
    </div>
  </div>
</template>

<script setup>
import { useAuthStore } from './store/auth'
import axios from 'axios'

const auth = useAuthStore()

if (auth.token) {
  axios.defaults.headers.common['Authorization'] = `Bearer ${auth.token}`
}
</script>

