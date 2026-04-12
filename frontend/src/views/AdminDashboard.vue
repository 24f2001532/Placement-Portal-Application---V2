<template>
  <div>
    <h2>Admin Dashboard</h2>
    <div class="row mt-4 mb-4">
      <div class="col-md-4">
        <div class="card text-white bg-primary mb-3">
          <div class="card-body">
            <h5 class="card-title">Total Students</h5>
            <p class="card-text fs-2">{{ stats.total_students }}</p>
          </div>
        </div>
      </div>
      <div class="col-md-4">
        <div class="card text-white bg-success mb-3">
          <div class="card-body">
            <h5 class="card-title">Total Companies</h5>
            <p class="card-text fs-2">{{ stats.total_companies }}</p>
          </div>
        </div>
      </div>
      <div class="col-md-4">
        <div class="card text-white bg-info mb-3">
          <div class="card-body">
            <h5 class="card-title">Total Drives</h5>
            <p class="card-text fs-2">{{ stats.total_drives }}</p>
          </div>
        </div>
      </div>
    </div>

    <!-- Search Input -->
    <div class="mb-4">
      <input type="text" class="form-control form-control-lg" placeholder="Search for students or companies by name, email, or branch..." v-model="searchQuery">
    </div>

    <!-- Management Tabs -->
    <ul class="nav nav-tabs mb-3">
      <li class="nav-item">
        <a class="nav-link" :class="{active: tab==='companies'}" @click="tab='companies'" href="#">Companies</a>
      </li>
      <li class="nav-item">
        <a class="nav-link" :class="{active: tab==='students'}" @click="tab='students'" href="#">Students</a>
      </li>
      <li class="nav-item">
        <a class="nav-link" :class="{active: tab==='drives'}" @click="tab='drives'" href="#">Placement Drives</a>
      </li>
      <li class="nav-item">
        <a class="nav-link" :class="{active: tab==='applications'}" @click="tab='applications'" href="#">All Applications</a>
      </li>
    </ul>

    <div v-if="tab === 'companies'" class="table-responsive">
      <h4>Manage Companies</h4>
      <table class="table table-striped">
        <thead>
          <tr>
            <th>Company Name</th>
            <th>Email</th>
            <th>Status</th>
            <th>Account</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="c in filteredCompanies" :key="c.id">
            <td>{{ c.company_name }}</td>
            <td>{{ c.email }}</td>
            <td>
              <span class="badge" :class="{'bg-warning': c.approval_status==='Pending', 'bg-success': c.approval_status==='Approved', 'bg-danger': c.approval_status==='Rejected'}">
                {{ c.approval_status }}
              </span>
            </td>
            <td>{{ c.active ? 'Active' : 'Deactivated' }}</td>
            <td>
              <button class="btn btn-sm btn-success me-1" @click="updateCompanyStatus(c.id, 'Approved')" v-if="c.approval_status !== 'Approved'">Approve</button>
              <button class="btn btn-sm btn-danger me-1" @click="updateCompanyStatus(c.id, 'Rejected')" v-if="c.approval_status !== 'Rejected'">Reject</button>
              <button class="btn btn-sm btn-dark" @click="toggleUserActive(c.user_id)">Toggle Access</button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <div v-if="tab === 'students'" class="table-responsive">
      <h4>Manage Students</h4>
      <table class="table table-striped">
        <thead>
          <tr>
            <th>Full Name</th>
            <th>Email</th>
            <th>Branch</th>
            <th>CGPA</th>
            <th>Account</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="s in filteredStudents" :key="s.id">
            <td>{{ s.full_name }}</td>
            <td>{{ s.email }}</td>
            <td>{{ s.branch }}</td>
            <td>{{ s.cgpa }}</td>
            <td>
              <span class="badge" :class="{'bg-success': s.active, 'bg-danger': !s.active}">
                {{ s.active ? 'Active' : 'Deactivated' }}
              </span>
            </td>
            <td>
              <button class="btn btn-sm" :class="s.active ? 'btn-danger' : 'btn-success'" @click="toggleUserActive(s.user_id)">
                {{ s.active ? 'Blacklist' : 'Activate' }}
              </button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <div v-if="tab === 'drives'" class="table-responsive">
      <h4>Manage Placement Drives</h4>
      <table class="table table-striped">
        <thead>
          <tr>
            <th>Company</th>
            <th>Job Title</th>
            <th>Deadline</th>
            <th>Status</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="d in drives" :key="d.id">
            <td>{{ d.company_name }}</td>
            <td>{{ d.job_title }}</td>
            <td>{{ new Date(d.deadline).toLocaleDateString() }}</td>
            <td>
              <span class="badge" :class="{'bg-warning': d.status==='Pending', 'bg-success': d.status==='Approved', 'bg-secondary': d.status==='Closed'}">
                {{ d.status }}
              </span>
            </td>
            <td>
              <button class="btn btn-sm btn-success me-1" @click="updateDriveStatus(d.id, 'Approved')" v-if="d.status !== 'Approved'">Approve</button>
              <button class="btn btn-sm btn-danger" @click="updateDriveStatus(d.id, 'Rejected')" v-if="d.status !== 'Rejected'">Reject</button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- Application Master Table -->
    <div v-if="tab === 'applications'" class="table-responsive">
      <h4>Master Application Tracker</h4>
      <table class="table table-striped align-middle mt-3">
        <thead>
          <tr>
            <th>Student Info</th>
            <th>Company</th>
            <th>Target Drive (Role)</th>
            <th>Date Applied</th>
            <th>Final Status</th>
            <th>Interview</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="app in filteredApplications" :key="app.id">
            <td><strong>{{ app.student_name }}</strong><br/><small class="text-muted">{{ app.student_branch }}</small></td>
            <td>{{ app.company_name }}</td>
            <td>{{ app.job_title }}</td>
            <td>{{ new Date(app.applied_on).toLocaleDateString() }}</td>
            <td>
              <span class="badge" :class="{'bg-primary': app.status==='Applied', 'bg-info': app.status==='Shortlisted', 'bg-success': app.status==='Selected', 'bg-danger': app.status==='Rejected'}">
                {{ app.status }}
              </span>
            </td>
            <td>
              <span v-if="app.interview_date" class="text-success fw-bold">{{ new Date(app.interview_date).toLocaleString() }}</span>
              <span v-else class="text-muted">-</span>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import axios from 'axios'

const stats = ref({})
const companies = ref([])
const students = ref([])
const drives = ref([])
const applications = ref([])
const tab = ref('companies')
const searchQuery = ref('')

const filteredCompanies = computed(() => {
  const query = searchQuery.value.toLowerCase()
  return companies.value.filter(c => 
    c.company_name.toLowerCase().includes(query) || 
    c.email.toLowerCase().includes(query)
  )
})

const filteredStudents = computed(() => {
  const query = searchQuery.value.toLowerCase()
  return students.value.filter(s => 
    s.full_name.toLowerCase().includes(query) || 
    s.email.toLowerCase().includes(query) || 
    s.branch.toLowerCase().includes(query)
  )
})

const filteredApplications = computed(() => {
  const query = searchQuery.value.toLowerCase()
  return applications.value.filter(a => 
    a.student_name.toLowerCase().includes(query) || 
    a.company_name.toLowerCase().includes(query) || 
    a.job_title.toLowerCase().includes(query)
  )
})

const fetchData = async () => {
  const [statsRes, compRes, driveRes, studentRes, appRes] = await Promise.all([
    axios.get('http://localhost:5002/api/admin/dashboard'),
    axios.get('http://localhost:5002/api/admin/companies'),
    axios.get('http://localhost:5002/api/admin/drives'),
    axios.get('http://localhost:5002/api/admin/students'),
    axios.get('http://localhost:5002/api/admin/applications')
  ])
  stats.value = statsRes.data
  companies.value = compRes.data
  drives.value = driveRes.data
  students.value = studentRes.data
  applications.value = appRes.data
}

onMounted(fetchData)

const updateCompanyStatus = async (id, status) => {
  await axios.post(`http://localhost:5002/api/admin/companies/${id}/approve`, { status })
  
  // Reactively alter state locally instead of causing 5 HTTP fetches!
  const c = companies.value.find(comp => comp.id === id)
  if (c) c.approval_status = status
  
  // Simulate explicit DB cascade for the Drives tab visually seamlessly
  if (status === 'Approved') {
      drives.value.forEach(d => { if(d.company_name === c.company_name) d.status = 'Approved' })
  } else if (status === 'Rejected') {
      drives.value.forEach(d => { if(d.company_name === c.company_name) d.status = 'Cancelled' })
  }
}

const updateDriveStatus = async (id, status) => {
  await axios.post(`http://localhost:5002/api/admin/drives/${id}/approve`, { status })
  const d = drives.value.find(drive => drive.id === id)
  if (d) d.status = status
}

const toggleUserActive = async (user_id) => {
  await axios.post(`http://localhost:5002/api/admin/users/${user_id}/toggle_active`)
  
  // Search Students
  let usr = students.value.find(s => s.user_id === user_id)
  if (usr) {
      usr.active = !usr.active; return;
  }
  
  // Search Companies instead dynamically
  usr = companies.value.find(c => c.user_id === user_id)
  if (usr) {
      usr.active = !usr.active
      if (!usr.active) {
          drives.value.forEach(d => { if(d.company_name === usr.company_name) d.status = 'Cancelled' })
      } else if (usr.approval_status === 'Approved') {
          drives.value.forEach(d => { if(d.company_name === usr.company_name) d.status = 'Approved' })
      }
  }
}
</script>
