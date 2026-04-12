<template>
  <div>
    <div class="row align-items-center mb-4">
      <div class="col-md-8">
        <h2>{{ profile.company_name || 'Company Hub' }}</h2>
        <p class="text-muted mb-0">
          <strong>HR Contact:</strong> {{ profile.hr_contact }} | 
          <strong>Website:</strong> <a :href="profile.website" target="_blank">{{ profile.website }}</a>
        </p>
      </div>
      <div class="col-md-4 text-end">
        <span class="badge px-3 py-2 fs-6 shadow-sm" :class="{'bg-success': profile.approval_status==='Approved', 'bg-warning text-dark': profile.approval_status==='Pending'}">
          Status: {{ profile.approval_status }}
        </span>
      </div>
    </div>

    <div v-if="profile.approval_status !== 'Approved'" class="alert alert-warning shadow-sm">
      Your company account is pending approval by the admin. You cannot create drives until approved.
    </div>

    <ul class="nav nav-tabs mb-4">
      <li class="nav-item">
        <a class="nav-link" :class="{active: tab==='drives'}" @click="tab='drives'" href="#">My Drives</a>
      </li>
      <li class="nav-item" v-if="profile.approval_status === 'Approved'">
        <a class="nav-link" :class="{active: tab==='create'}" @click="tab='create'" href="#">Create Drive</a>
      </li>
    </ul>

    <div v-if="tab === 'drives'">
      <div class="d-flex justify-content-between align-items-center mb-3">
         <h4 v-if="drives.length > 0">Active Deployment Drives</h4>
         <div v-else class="text-muted">No placement drives found.</div>
         <button v-if="drives.length > 0" class="btn btn-outline-success" @click="exportCSV" :disabled="exporting">
             {{ exporting ? 'Executing Batch...' : 'Export Global CSV' }}
         </button>
      </div>
      
      <div v-if="exportMsg" class="alert alert-info">{{ exportMsg }}</div>
      <div class="card mb-3" v-for="d in drives" :key="d.id">
        <div class="card-body">
          <div class="d-flex justify-content-between">
            <h5 class="card-title">{{ d.job_title }}</h5>
            <span class="badge bg-secondary">{{ d.status }}</span>
          </div>
          <p class="card-text text-muted">Deadline: {{ new Date(d.deadline).toLocaleString() }} | Applicants: {{ d.applicants_count }}</p>
          <button class="btn btn-primary btn-sm" @click="viewApplications(d)">View Applications</button>
        </div>
      </div>
    </div>

    <div v-if="tab === 'create'">
      <div class="card">
        <div class="card-body">
          <form @submit.prevent="createDrive">
            <div class="mb-3"><label>Job Title</label><input type="text" class="form-control" v-model="newDrive.job_title" required></div>
            <div class="mb-3"><label>Description</label><textarea class="form-control" v-model="newDrive.description" required></textarea></div>
            <div class="mb-3"><label>Eligibility Branch (Or 'All')</label><input type="text" class="form-control" v-model="newDrive.eligibility_branch" required></div>
            <div class="mb-3"><label>Eligibility CGPA</label><input type="number" step="0.01" class="form-control" v-model="newDrive.eligibility_cgpa" required></div>
            <div class="mb-3"><label>Application Deadline</label><input type="datetime-local" class="form-control" v-model="newDrive.deadline" required></div>
            <button type="submit" class="btn btn-success">Submit for Approval</button>
          </form>
        </div>
      </div>
    </div>

    <div v-if="tab === 'applications'" class="mt-4 table-responsive">
      <button class="btn btn-outline-secondary mb-3" @click="tab='drives'">&larr; Back to Drives</button>
      <h4>Applications for: {{ selectedDrive?.job_title }}</h4>
      <table class="table align-middle">
        <thead><tr><th>Student</th><th>Branch</th><th>CGPA</th><th>Status</th><th>Actions & Scheduling</th></tr></thead>
        <tbody>
          <tr v-for="a in applications" :key="a.application_id">
            <td>{{ a.student_name }} <br><small><a :href="a.resume_url" target="_blank" v-if="a.resume_url">Resume</a></small></td>
            <td>{{ a.student_branch }}</td>
            <td>{{ a.student_cgpa }}</td>
            <td><strong>{{ a.status }}</strong></td>
            <td>
              <div class="d-flex flex-column gap-2" style="max-width: 220px;">
                <select class="form-select form-select-sm" v-model="a.status" @change="updateStatus(a.application_id, a.status, null)">
                  <option value="Applied">Applied</option>
                  <option value="Shortlisted">Shortlisted</option>
                  <option value="Selected">Selected</option>
                  <option value="Rejected">Rejected</option>
                </select>
                
                <!-- Display interactive calendar logic if valid statuses are met -->
                <div v-if="a.status === 'Shortlisted' || a.status === 'Selected'" class="input-group input-group-sm">
                   <input type="datetime-local" class="form-control" v-model="a.new_interview_date">
                   <button class="btn btn-primary" @click="updateStatus(a.application_id, a.status, a.new_interview_date)">Save</button>
                </div>
                
                <small v-if="a.interview_date" class="text-success fw-bold">Scheduled: {{ new Date(a.interview_date).toLocaleString() }}</small>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import axios from 'axios'

const profile = ref({})
const drives = ref([])
const tab = ref('drives')
const newDrive = ref({
  job_title: '', description: '', eligibility_branch: 'All', eligibility_cgpa: 0, deadline: ''
})
const selectedDrive = ref(null)
const applications = ref([])
const exporting = ref(false)
const exportMsg = ref('')

const fetchData = async () => {
  const [profRes, drivesRes] = await Promise.all([
    axios.get('http://localhost:5002/api/company/profile'),
    axios.get('http://localhost:5002/api/company/drives')
  ])
  profile.value = profRes.data
  drives.value = drivesRes.data
}

onMounted(fetchData)

const createDrive = async () => {
  const payload = { ...newDrive.value, deadline: new Date(newDrive.value.deadline).toISOString() }
  await axios.post('http://localhost:5002/api/company/drives', payload)
  alert("Drive created and pending approval!")
  tab.value = 'drives'
  fetchData()
}

const viewApplications = async (drive) => {
  selectedDrive.value = drive
  const res = await axios.get(`http://localhost:5002/api/company/drives/${drive.id}/applications`)
  applications.value = res.data.map(app => ({
    ...app,
    new_interview_date: app.interview_date ? new Date(app.interview_date).toISOString().slice(0, 16) : ''
  }))
  tab.value = 'applications'
}

const updateStatus = async (appId, status, interviewDateStr=null) => {
  const payload = { status }
  if (interviewDateStr) {
     payload.interview_date = new Date(interviewDateStr).toISOString()
  }
  await axios.post(`http://localhost:5002/api/company/applications/${appId}/status`, payload)
  
  if (interviewDateStr) {
      alert("System updated successfully. Interview officially scheduled & saved!")
      // Reactively sync the view without doing a full network fetch
      const idx = applications.value.findIndex(a => a.application_id === appId)
      if (idx !== -1) applications.value[idx].interview_date = payload.interview_date
  }
}

const exportCSV = async () => {
  exporting.value = true
  exportMsg.value = "Starting secure export processing..."
  try {
    const res = await axios.post('http://localhost:5002/api/company/export')
    const taskId = res.data.task_id
    
    const interval = setInterval(async () => {
      const statusRes = await axios.get(`http://localhost:5002/api/company/export/status/${taskId}`)
      if (statusRes.data.status === 'Completed') {
        clearInterval(interval)
        exporting.value = false
        exportMsg.value = `Export ready: ${statusRes.data.result.file_url}`
        window.open(`http://localhost:5002${statusRes.data.result.file_url}`, '_blank')
      } else if (statusRes.data.status === 'Failed') {
        clearInterval(interval)
        exporting.value = false
        exportMsg.value = "Export failed securely."
      }
    }, 2000)
    
  } catch (err) {
     exporting.value = false
     exportMsg.value = "Failed to start export task"
  }
}    
</script>
