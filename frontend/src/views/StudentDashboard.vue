<template>
  <div>
    <h2>Student Center</h2>
    
    <ul class="nav nav-tabs mb-4">
      <li class="nav-item">
        <a class="nav-link" :class="{active: tab==='drives'}" @click="tab='drives'" href="#">Available Drives</a>
      </li>
      <li class="nav-item">
        <a class="nav-link" :class="{active: tab==='applications'}" @click="tab='applications'" href="#">My Applications</a>
      </li>
      <li class="nav-item">
        <a class="nav-link" :class="{active: tab==='profile'}" @click="tab='profile'" href="#">Profile Options</a>
      </li>
    </ul>

    <div v-if="tab === 'drives'">
      <div class="row align-items-center mb-3">
        <div class="col-md-8">
          <input type="text" class="form-control form-control-lg" placeholder="Search for jobs or companies..." v-model="searchQuery">
        </div>
        <div class="col-md-4 text-end pt-2">
           <div class="form-check form-switch d-inline-block">
             <input class="form-check-input" type="checkbox" id="eligibilityFilter" v-model="showOnlyEligible">
             <label class="form-check-label" for="eligibilityFilter">Show only Eligible Drives</label>
           </div>
        </div>
      </div>
      
      <div v-if="filteredDrives.length === 0" class="text-muted">No placement drives found matching your criteria.</div>
      <div class="row">
        <div class="col-md-6 mb-3" v-for="d in filteredDrives" :key="d.id">
          <div class="card h-100" :class="{'border-success': d.eligible}">
            <div class="card-body">
              <h5 class="card-title">{{ d.job_title }} <small class="text-muted">at {{ d.company_name }}</small></h5>
              <p class="card-text">{{ d.description }}</p>
              <ul class="list-unstyled mb-3">
                <li><strong>Eligibility:</strong> {{ d.eligibility_branch }} | {{ d.eligibility_cgpa }} CGPA</li>
                <li><strong>Deadline:</strong> {{ new Date(d.deadline).toLocaleString() }}</li>
              </ul>
              <div v-if="!d.eligible" class="alert alert-warning py-1 px-2 mb-0">Not Eligible</div>
              <button v-else class="btn btn-primary" @click="applyDrive(d.id)" :disabled="hasApplied(d.id)">
                {{ hasApplied(d.id) ? 'Applied' : 'Apply Now' }}
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <div v-if="tab === 'applications'">
      <div class="d-flex justify-content-between mb-3">
        <h4>Application History</h4>
        <button class="btn btn-outline-success btn-sm" @click="exportCSV" :disabled="exporting">
          {{ exporting ? 'Generating...' : 'Export as CSV' }}
        </button>
      </div>
      <div v-if="exportMsg" class="alert alert-info">{{ exportMsg }}</div>
      
      <div class="table-responsive">
        <table class="table table-hover mt-3 align-middle">
          <thead>
            <tr><th>Company</th><th>Job Title</th><th>Date Applied</th><th>Status</th><th>Interview Date</th></tr>
          </thead>
          <tbody>
            <tr v-for="a in applications" :key="a.application_id">
              <td>{{ a.company_name }}</td>
              <td>{{ a.job_title }}</td>
              <td>{{ new Date(a.applied_on).toLocaleDateString() }}</td>
              <td>
                <span class="badge" :class="{'bg-primary': a.status==='Applied', 'bg-info': a.status==='Shortlisted', 'bg-success': a.status==='Selected', 'bg-danger': a.status==='Rejected'}">
                  {{ a.status }}
                </span>
              </td>
              <td>
                <span v-if="a.interview_date" class="text-success fw-bold">{{ new Date(a.interview_date).toLocaleString() }}</span>
                <span v-else class="text-muted">-</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <div v-if="tab === 'profile'">
      <div class="card">
         <div class="card-body">
           <form @submit.prevent="updateProfile">
             <div class="mb-3"><label>Full Name</label><input type="text" class="form-control" v-model="profile.full_name"></div>
             <div class="mb-3"><label>Branch</label><input type="text" class="form-control" v-model="profile.branch"></div>
             <div class="mb-3"><label>CGPA</label><input type="number" step="0.01" class="form-control" v-model="profile.cgpa"></div>
             <div class="mb-3"><label>Resume Link</label><input type="url" class="form-control" v-model="profile.resume_url"></div>
             <button type="submit" class="btn btn-primary">Update Profile</button>
           </form>
         </div>
      </div>
    </div>

  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import axios from 'axios'

const drives = ref([])
const applications = ref([])
const profile = ref({})
const tab = ref('drives')
const exporting = ref(false)
const exportMsg = ref('')
const searchQuery = ref('')
const showOnlyEligible = ref(false)

const filteredDrives = computed(() => {
  let result = drives.value;
  
  if (showOnlyEligible.value) {
    result = result.filter(d => d.eligible);
  }
  
  if (searchQuery.value) {
    const q = searchQuery.value.toLowerCase()
    result = result.filter(d => 
      d.job_title.toLowerCase().includes(q) || 
      d.company_name.toLowerCase().includes(q) ||
      d.description.toLowerCase().includes(q)
    )
  }
  
  return result;
})

const fetchData = async () => {
  const [drivesRes, appsRes, profRes] = await Promise.all([
    axios.get('http://localhost:5002/api/student/drives'),
    axios.get('http://localhost:5002/api/student/applications'),
    axios.get('http://localhost:5002/api/student/profile')
  ])
  drives.value = drivesRes.data
  applications.value = appsRes.data
  profile.value = profRes.data
}

onMounted(fetchData)

const hasApplied = (driveId) => {
  return applications.value.some(a => a.drive_id === driveId)
}

const applyDrive = async (driveId) => {
  try {
    await axios.post(`http://localhost:5002/api/student/apply/${driveId}`)
    alert("Application submitted!")
    fetchData()
  } catch (err) {
    alert(err.response?.data?.message || "Failed to apply")
  }
}

const updateProfile = async () => {
  await axios.put('http://localhost:5002/api/student/profile', profile.value)
  alert('Profile updated')
}

const exportCSV = async () => {
  exporting.value = true
  exportMsg.value = "Starting export process..."
  try {
    const res = await axios.post('http://localhost:5002/api/student/export')
    const taskId = res.data.task_id
    
    // Simple polling for dummy async task
    const interval = setInterval(async () => {
      const statusRes = await axios.get(`http://localhost:5002/api/student/export/status/${taskId}`)
      if (statusRes.data.status === 'Completed') {
        clearInterval(interval)
        exporting.value = false
        exportMsg.value = `Export ready: ${statusRes.data.result.file_url}`
        // Trigger download
        window.open(`http://localhost:5002${statusRes.data.result.file_url}`, '_blank')
      } else if (statusRes.data.status === 'Failed') {
        clearInterval(interval)
        exporting.value = false
        exportMsg.value = "Export failed"
      }
    }, 2000)
    
  } catch (err) {
     exporting.value = false
     exportMsg.value = "Failed to start export task"
  }
}
</script>
