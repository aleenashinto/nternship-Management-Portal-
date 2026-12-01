// Comprehensive Client-Side Demo Mock Data Engine
// Allows the deployed Vercel frontend to run with full interactivity even when deployed purely as a static SPA.
import {
  SYSTEM_FIELDS,
  autoDetectColumnMapping,
  validateInternRows,
  calculateDuration,
  sanitizeSpreadsheetCell,
  generateUniqueInternUsername,
  generateTemporaryPassword,
  hashCredentialSync,
  calculateCalendarMonthPeriods,
  isSpecialBeatDataAnalytics,
} from '../utils/internSpreadsheet';

const INITIAL_USERS = {
  admin: {
    id: 1,
    username: 'admin',
    email: 'admin@portal.example.com',
    first_name: 'System',
    last_name: 'Administrator',
    full_name: 'System Administrator',
    role: 'ADMIN',
    phone: '+1 (555) 000-0000',
    is_active_intern: true,
  },
  hr_manager: {
    id: 2,
    username: 'hr_manager',
    email: 'hr@portal.example.com',
    first_name: 'Sarah',
    last_name: 'Connor',
    full_name: 'Sarah Connor',
    role: 'HR',
    phone: '+1 (555) 234-5678',
    is_active_intern: true,
  },
  lead_mentor: {
    id: 3,
    username: 'lead_mentor',
    email: 'mentor@portal.example.com',
    first_name: 'David',
    last_name: 'Miller',
    full_name: 'David Miller',
    role: 'MENTOR',
    phone: '+1 (555) 345-6789',
    work_start_time: '09:00',
    work_end_time: '17:30',
    assigned_intern_count: 2,
    is_active_intern: true,
  },
  intern_emma: {
    id: 4,
    intern_code: 'INT-2026-0001',
    username: 'intern_emma',
    email: 'emma.watson@example.com',
    first_name: 'Emma',
    last_name: 'Watson',
    full_name: 'Emma Watson',
    fullName: 'Emma Watson',
    role: 'INTERN',
    phone: '+1 (555) 567-8901',
    gender: 'Female',
    college: 'Harvard University',
    course: 'M.S. in Data Analytics',
    course_name: 'M.S. in Data Analytics',
    courseName: 'M.S. in Data Analytics',
    course_code: 'DA01',
    courseCode: 'DA01',
    batch: 'Batch 2026-A',
    joining_date: '2026-06-01',
    joiningDate: '2026-06-01',
    department: 'Data Analytics',
    department_name: 'Data Analytics',
    internship_role: 'Data Analytics Intern',
    start_date: '2026-06-01',
    end_date: '2026-09-30',
    duration: '4 Months',
    internship_duration: '4 Months',
    address: '12 Ocean Drive, Cambridge, MA',
    education_qualification: 'M.S. in Data Analytics',
    source: 'BEAT',
    assigned_mentor: 3,
    assigned_mentor_name: 'David Miller',
    hr_contact: 2,
    hr_contact_name: 'Sarah Connor',
    status: 'Active',
    intern_status: 'Active',
    must_change_password: false,
    mustChangePassword: false,
    is_active_intern: true,
  },
  intern_john: {
    id: 5,
    intern_code: 'INT-2026-0002',
    username: 'intern_john',
    email: 'john.doe@example.com',
    first_name: 'John',
    last_name: 'Doe',
    full_name: 'John Doe',
    fullName: 'John Doe',
    role: 'INTERN',
    phone: '+1 (555) 456-7890',
    phone2: '+1 (555) 456-7891',
    gender: 'Male',
    college: 'Stanford University',
    course: 'Python Full Stack Development',
    course_name: 'Python Full Stack Development',
    courseName: 'Python Full Stack Development',
    course_code: 'PYFS01',
    courseCode: 'PYFS01',
    batch: 'Batch 2026-A',
    joining_date: '2026-06-15',
    joiningDate: '2026-06-15',
    department: 'Data Science',
    department_name: 'Data Science',
    internship_role: 'Data Science Intern',
    start_date: '2026-06-15',
    end_date: '2026-09-14',
    duration: '3 Months',
    internship_duration: '3 Months',
    address: '742 Evergreen Terrace, Springfield',
    education_qualification: 'Python Full Stack Development',
    source: 'Direct DatGUC',
    assigned_mentor: 3,
    assigned_mentor_name: 'David Miller',
    hr_contact: 2,
    hr_contact_name: 'Sarah Connor',
    status: 'Active',
    intern_status: 'Active',
    must_change_password: false,
    mustChangePassword: false,
    is_active_intern: true,
  },
  intern_alex: {
    id: 6,
    intern_code: 'INT-2026-0003',
    username: 'intern_alex',
    email: 'alex.smith@example.com',
    first_name: 'Alex',
    last_name: 'Smith',
    full_name: 'Alex Smith',
    fullName: 'Alex Smith',
    role: 'INTERN',
    phone: '+1 (555) 678-9012',
    gender: 'Male',
    college: 'UC Berkeley',
    course: 'Applied AI & Machine Learning',
    course_name: 'Applied AI & Machine Learning',
    courseName: 'Applied AI & Machine Learning',
    course_code: 'AIML01',
    courseCode: 'AIML01',
    batch: 'Batch 2026-B',
    joining_date: '2026-07-01',
    joiningDate: '2026-07-01',
    department: 'Financial Analytics',
    department_name: 'Financial Analytics',
    internship_role: 'Financial Analytics Intern',
    start_date: '2026-07-01',
    end_date: '2026-08-31',
    duration: '2 Months',
    internship_duration: '2 Months',
    address: '89 Silicon Blvd, San Jose, CA',
    education_qualification: 'Applied AI & Machine Learning',
    source: 'BEAT',
    assigned_mentor: null,
    assigned_mentor_name: null,
    hr_contact: 2,
    hr_contact_name: 'Sarah Connor',
    status: 'Active',
    intern_status: 'Active',
    must_change_password: false,
    mustChangePassword: false,
    is_active_intern: true,
  },
};

const INITIAL_PROJECTS = [
  {
    id: 1,
    title: 'Sales Dashboard & Executive KPI Analytics',
    department: 'Data Analytics',
    project_duration: '1 Month',
    duration_months: 1,
    tools_used: ['Excel', 'SQL', 'Power BI'],
    instructions: `1. Clean and preprocess regional retail sales transaction history.
2. Design an interactive Sales Dashboard tracking YoY revenue, margin, and SKU velocity.
3. Build automated SQL summary views for executive review.`,
    data_source_type: 'DATABASE',
    data_source_description: 'PostgreSQL replica: db.internship.local:5432/analytics_sales',
    created_by: 3,
    created_by_name: 'David Miller',
    active_assignments_count: 2,
    created_at: new Date(Date.now() - 14 * 86400000).toISOString(),
  },
  {
    id: 2,
    title: 'Customer Analysis & Churn Retention Modeling',
    department: 'Data Analytics',
    project_duration: '1 Month',
    duration_months: 1,
    tools_used: ['Python', 'SQL', 'Tableau'],
    instructions: `1. Segment customer cohorts by RFM (Recency, Frequency, Monetary) metrics.
2. Identify top churn factors (inactivity, return frequency, support tickets).
3. Build an interactive retention dashboard with actionable cohort recommendations.`,
    data_source_type: 'DATABASE',
    data_source_description: 'PostgreSQL replica: db.internship.local:5432/analytics_customers',
    created_by: 3,
    created_by_name: 'David Miller',
    active_assignments_count: 1,
    created_at: new Date(Date.now() - 20 * 86400000).toISOString(),
  },
  {
    id: 3,
    title: 'Business Intelligence & Multi-Channel Warehouse Reporting',
    department: 'Data Analytics',
    project_duration: '1 Month',
    duration_months: 1,
    tools_used: ['SQL', 'Power BI', 'Tableau'],
    instructions: `1. Integrate multi-channel supply chain and inventory datasets.
2. Build star-schema dimensional models and DAX measures.
3. Publish automated Business Intelligence scorecards.`,
    data_source_type: 'FILE',
    data_source_description: 'Enterprise Data Warehouse star-schema extracts (CSV / Parquet).',
    created_by: 3,
    created_by_name: 'David Miller',
    active_assignments_count: 1,
    created_at: new Date(Date.now() - 10 * 86400000).toISOString(),
  },
  {
    id: 4,
    title: 'Predictive Analytics & Demand Forecasting Engine',
    department: 'Data Analytics',
    project_duration: '1 Month',
    duration_months: 1,
    tools_used: ['Python', 'SQL', 'Excel'],
    instructions: `1. Build time-series and gradient-boosted demand forecasting models.
2. Evaluate RMSE, MAE, and MAPE across seasonal holdout sets.
3. Deliver executive forecast presentation.`,
    data_source_type: 'API',
    data_source_description: 'Internal Forecasting REST API & Historical Time-Series Store.',
    created_by: 3,
    created_by_name: 'David Miller',
    active_assignments_count: 1,
    created_at: new Date(Date.now() - 7 * 86400000).toISOString(),
  },
];

const INITIAL_ASSIGNMENTS = [
  {
    id: 101,
    project: 2,
    project_title: 'Financial Portfolio Risk & Monte Carlo Stress Testing',
    project_details: INITIAL_PROJECTS[1],
    intern: 4,
    intern_name: 'Emma Watson',
    intern_email: 'emma.watson@example.com',
    mentor: 3,
    mentor_name: 'David Miller',
    assigned_date: new Date(Date.now() - 20 * 86400000).toISOString().split('T')[0],
    due_date: new Date(Date.now() - 5 * 86400000).toISOString().split('T')[0],
    status: 'COMPLETED',
    score: 94.5,
    evaluation_notes: 'Exceptional modeling logic and crisp presentation of simulation percentiles.',
    evaluated_at: new Date(Date.now() - 4 * 86400000).toISOString(),
    submission_notes: 'Completed Jupyter notebook and executive slides attached.',
    submitted_at: new Date(Date.now() - 6 * 86400000).toISOString(),
  },
  {
    id: 102,
    project: 1,
    project_title: 'E-Commerce Customer Churn Prediction & Retention Analytics',
    project_details: INITIAL_PROJECTS[0],
    intern: 4,
    intern_name: 'Emma Watson',
    intern_email: 'emma.watson@example.com',
    mentor: 3,
    mentor_name: 'David Miller',
    assigned_date: new Date(Date.now() - 14 * 86400000).toISOString().split('T')[0],
    due_date: new Date(Date.now() + 2 * 86400000).toISOString().split('T')[0],
    status: 'SUBMITTED',
    score: null,
    evaluation_notes: '',
    submission_notes: 'Model achieves 89% AUC-ROC. Tableau workbook packaged.',
    submitted_at: new Date(Date.now() - 6 * 3600000).toISOString(),
  },
  {
    id: 103,
    project: 1,
    project_title: 'E-Commerce Customer Churn Prediction & Retention Analytics',
    project_details: INITIAL_PROJECTS[0],
    intern: 5,
    intern_name: 'John Doe',
    intern_email: 'john.doe@example.com',
    mentor: 3,
    mentor_name: 'David Miller',
    assigned_date: new Date(Date.now() - 7 * 86400000).toISOString().split('T')[0],
    due_date: new Date(Date.now() + 4 * 86400000).toISOString().split('T')[0],
    status: 'IN_PROGRESS',
    score: null,
    evaluation_notes: '',
    submission_notes: '',
    submitted_at: null,
  },
];

const INITIAL_PRESENTATIONS = [
  {
    id: 1,
    project: 1,
    project_title: 'E-Commerce Customer Churn Prediction & Retention Analytics',
    intern: 4,
    intern_name: 'Emma Watson',
    mentor: 3,
    mentor_name: 'David Miller',
    presentation_date: new Date(Date.now() + 86400000).toISOString().split('T')[0],
    presentation_time: '14:00',
    google_meet_link: 'https://meet.google.com/abc-intern-demo',
    status: 'SCHEDULED',
    notes: 'Final walkthrough of customer churn dashboard and findings.',
  },
];

const INITIAL_CERTIFICATES = [
  {
    id: 1,
    intern: 4,
    intern_name: 'Emma Watson',
    intern_email: 'emma.watson@example.com',
    status: 'PENDING',
    certificate_number: null,
    certificate_file: null,
    rejection_reason: '',
    approved_by: null,
    approved_by_name: null,
    completed_projects_count: 1,
    request_date: new Date(Date.now() - 2 * 3600000).toISOString(),
    approval_date: null,
  },
];

const INITIAL_EXTENSIONS = [
  {
    id: 1,
    assignment: 103,
    project_title: 'E-Commerce Customer Churn Prediction & Retention Analytics',
    current_due_date: new Date(Date.now() + 4 * 86400000).toISOString().split('T')[0],
    intern: 5,
    intern_name: 'John Doe',
    reason: 'Mid-term academic examinations require 3 additional days for model evaluation.',
    requested_date: new Date(Date.now() + 7 * 86400000).toISOString().split('T')[0],
    status: 'PENDING',
    mentor_notes: '',
    created_at: new Date(Date.now() - 24 * 3600000).toISOString(),
  },
];

const INITIAL_NOTIFICATIONS = [
  {
    id: 1,
    title: 'Project Evaluation Completed',
    message: "Your mentor evaluated 'Financial Portfolio Risk & Monte Carlo Stress Testing'. Score: 94.5/100.",
    notification_type: 'EVALUATION',
    link: '/intern/projects',
    is_read: false,
    created_at: new Date().toISOString(),
  },
  {
    id: 2,
    title: 'Certificate Request Submitted',
    message: 'Emma Watson has completed internship milestones and requested certificate approval.',
    notification_type: 'CERTIFICATE_STATUS',
    link: '/hr/certificates',
    is_read: false,
    created_at: new Date(Date.now() - 2 * 3600000).toISOString(),
  },
];

// Helper to get or set local store
const getStore = (key, defaultVal) => {
  try {
    const val = localStorage.getItem(`portal_mock_${key}`);
    if (!val) {
      localStorage.setItem(`portal_mock_${key}`, JSON.stringify(defaultVal));
      return defaultVal;
    }
    return JSON.parse(val);
  } catch {
    return defaultVal;
  }
};

const setStore = (key, val) => {
  try {
    localStorage.setItem(`portal_mock_${key}`, JSON.stringify(val));
  } catch (e) {
    console.error(e);
  }
};

export const handleMockRequest = async (url, method = 'get', data = null) => {
  // 1. Clean URL
  let cleanUrl = url || '';
  try {
    if (cleanUrl.startsWith('http')) {
      cleanUrl = new URL(cleanUrl).pathname;
    }
  } catch {}
  cleanUrl = cleanUrl.split('?')[0]; // strip query string
  cleanUrl = cleanUrl.replace(/^\/api/, '').replace(/\/$/, '');

  // 2. Parse data safely whether it is JSON String, FormData, or Object
  let parsedData = data;
  if (typeof data === 'string') {
    try {
      parsedData = JSON.parse(data);
    } catch {
      parsedData = {};
    }
  } else if (data && typeof data === 'object' && typeof data.entries === 'function') {
    // FormData
    parsedData = {};
    for (let [k, v] of data.entries()) {
      parsedData[k] = v;
    }
  } else if (!parsedData) {
    parsedData = {};
  }

  const activeUser = JSON.parse(localStorage.getItem('portal_user') || 'null');

  // 1. Auth Login
  if (cleanUrl === '/auth/login' && method.toLowerCase() === 'post') {
    const rawUser = parsedData?.username || '';
    const rawPass = parsedData?.password || '';
    const trimmedUser = rawUser.trim().toLowerCase();

    // Check rate limiting in localStorage
    const attemptsMap = getStore('login_attempts', {});
    const userAttempt = attemptsMap[trimmedUser] || { count: 0, lockedUntil: 0 };
    if (userAttempt.lockedUntil && Date.now() < userAttempt.lockedUntil) {
      throw {
        response: {
          status: 429,
          data: { detail: 'Too many failed login attempts. Please wait 5 minutes before trying again.' },
        },
      };
    }

    // 0. Check predefined core staff & demo users FIRST so HR/Admin/Mentor accounts are never shadowed
    const beatAlias = {
      'admin@beat.local': 'admin',
      'admin@portal.example.com': 'admin',
      'hr@beat.local': 'hr_manager',
      'hr@portal.example.com': 'hr_manager',
      'hr': 'hr_manager',
      'hr manager': 'hr_manager',
      'hrmanager': 'hr_manager',
      'sarah connor': 'hr_manager',
      'sarah.connor': 'hr_manager',
      'mentor@beat.local': 'lead_mentor',
      'mentor@portal.example.com': 'lead_mentor',
      'mentor1@beat.local': 'lead_mentor',
      'mentor2@beat.local': 'lead_mentor',
      'mentor': 'lead_mentor',
      'david miller': 'lead_mentor',
      'david.miller': 'lead_mentor',
      'intern1@beat.local': 'intern_emma',
      'intern2@beat.local': 'intern_john',
      'intern3@beat.local': 'intern_alex',
    };
    const predefinedUser = INITIAL_USERS[beatAlias[trimmedUser] || trimmedUser];
    if (predefinedUser && ['ADMIN', 'HR', 'MENTOR'].includes(predefinedUser.role)) {
      delete attemptsMap[trimmedUser];
      setStore('login_attempts', attemptsMap);
      localStorage.setItem('portal_user', JSON.stringify(predefinedUser));
      return {
        access: `mock_jwt_access_${predefinedUser.username}`,
        refresh: `mock_jwt_refresh_${predefinedUser.username}`,
        user: predefinedUser,
        must_change_password: false,
      };
    }

    // Check Admin Staff store (for any HR or Mentor created via Admin panel)
    const storedAdminStaff = getStore('admin_staff', [INITIAL_USERS.hr_manager, INITIAL_USERS.lead_mentor]);
    const matchedStaff = storedAdminStaff.find(
      (s) =>
        s &&
        ['ADMIN', 'HR', 'MENTOR'].includes(s.role) &&
        ((s.username || '').toLowerCase() === trimmedUser ||
          (s.email || '').toLowerCase() === trimmedUser ||
          (s.full_name || '').toLowerCase() === trimmedUser)
    );
    if (matchedStaff) {
      delete attemptsMap[trimmedUser];
      setStore('login_attempts', attemptsMap);
      const { password_hash, ...safeStaff } = matchedStaff;
      localStorage.setItem('portal_user', JSON.stringify(safeStaff));
      return {
        access: `mock_jwt_access_${safeStaff.username || trimmedUser}`,
        refresh: `mock_jwt_refresh_${safeStaff.username || trimmedUser}`,
        user: safeStaff,
        must_change_password: false,
      };
    }

    // Check dynamically registered/imported interns
    const storedInterns = getStore('interns', Object.values(INITIAL_USERS).filter(u => u.role === 'INTERN'));
    const matchedIntern = storedInterns.find(
      (i) =>
        (i.username || '').toLowerCase() === trimmedUser ||
        (i.email || '').toLowerCase() === trimmedUser
    );

    if (matchedIntern) {
      const statusLower = (matchedIntern.status || matchedIntern.intern_status || 'Active').toLowerCase();
      if (statusLower === 'inactive' || statusLower === 'terminated' || matchedIntern.is_active_intern === false) {
        throw {
          response: {
            status: 403,
            data: { detail: 'Your intern account is currently inactive. Please contact HR.' },
          },
        };
      }
      if (matchedIntern.password_hash) {
        const expectedHash = hashCredentialSync(rawPass);
        if (expectedHash !== matchedIntern.password_hash) {
          userAttempt.count += 1;
          if (userAttempt.count >= 5) {
            userAttempt.lockedUntil = Date.now() + 5 * 60 * 1000;
          }
          attemptsMap[trimmedUser] = userAttempt;
          setStore('login_attempts', attemptsMap);
          throw {
            response: {
              status: 401,
              data: { detail: 'Invalid username or password. Please try again.' },
            },
          };
        }
      }
      delete attemptsMap[trimmedUser];
      setStore('login_attempts', attemptsMap);
      const { password_hash, ...safeIntern } = matchedIntern;
      localStorage.setItem('portal_user', JSON.stringify(safeIntern));
      return {
        access: `mock_jwt_access_${trimmedUser}`,
        refresh: `mock_jwt_refresh_${trimmedUser}`,
        user: safeIntern,
        must_change_password: Boolean(safeIntern.must_change_password),
        mustChangePassword: Boolean(safeIntern.must_change_password),
      };
    }

    // Check dynamically created mentors
    const storedMentors = getStore('mentors', Object.values(INITIAL_USERS).filter(u => u.role === 'MENTOR'));
    const matchedMentor = storedMentors.find(
      (m) =>
        (m.username || '').toLowerCase() === trimmedUser ||
        (m.email || '').toLowerCase() === trimmedUser
    );
    if (matchedMentor) {
      const { password_hash, ...safeMentor } = matchedMentor;
      localStorage.setItem('portal_user', JSON.stringify(safeMentor));
      return {
        access: `mock_jwt_access_${trimmedUser}`,
        refresh: `mock_jwt_refresh_${trimmedUser}`,
        user: safeMentor,
        must_change_password: false,
      };
    }

    const u = INITIAL_USERS[beatAlias[trimmedUser] || trimmedUser];
    if (u) {
      localStorage.setItem('portal_user', JSON.stringify(u));
      return {
        access: `mock_jwt_access_${trimmedUser}`,
        refresh: `mock_jwt_refresh_${trimmedUser}`,
        user: u,
        must_change_password: false,
      };
    }

    // Dynamic role deduction for demo logins (supports "hr_manager", "hr manager", "hr-admin", etc.)
    let role = 'INTERN';
    if (
      trimmedUser === 'hr' ||
      trimmedUser.startsWith('hr_') ||
      trimmedUser.startsWith('hr ') ||
      trimmedUser.startsWith('hr-') ||
      trimmedUser.includes('hr manager') ||
      trimmedUser.includes('hrmanager') ||
      trimmedUser.startsWith('hr@')
    ) {
      role = 'HR';
    } else if (trimmedUser.includes('mentor') || trimmedUser.includes('lead')) {
      role = 'MENTOR';
    } else if (
      trimmedUser === 'admin' ||
      trimmedUser.startsWith('admin_') ||
      trimmedUser.startsWith('admin ') ||
      trimmedUser.startsWith('admin@') ||
      trimmedUser.includes('administrator')
    ) {
      role = 'ADMIN';
    }

    const fallbackUser = {
      id: Date.now(),
      username: rawUser || 'demo_user',
      email: `${trimmedUser || 'user'}@portal.example.com`,
      first_name: rawUser || 'Demo',
      last_name: 'User',
      full_name: (rawUser || 'Demo User'),
      role: role,
      is_active_intern: true,
      must_change_password: false,
      assigned_mentor_name: role === 'INTERN' ? 'David Miller' : null,
      assigned_mentor: role === 'INTERN' ? 3 : null,
    };

    localStorage.setItem('portal_user', JSON.stringify(fallbackUser));
    return {
      access: `mock_jwt_access_${trimmedUser}`,
      refresh: `mock_jwt_refresh_${trimmedUser}`,
      user: fallbackUser,
      must_change_password: false,
    };
  }

  // 1b. Change Password (First-Login Mandatory Password Change)
  if (cleanUrl === '/auth/change-password' && method.toLowerCase() === 'post') {
    const currentPassword = parsedData.current_password || parsedData.currentPassword || '';
    const newPassword = parsedData.new_password || parsedData.newPassword || '';
    const confirmPassword = parsedData.confirm_password || parsedData.confirmPassword || newPassword;

    if (!newPassword || newPassword.length < 8) {
      throw {
        response: {
          status: 400,
          data: { detail: 'New password must be at least 8 characters long.' },
        },
      };
    }
    if (newPassword !== confirmPassword) {
      throw {
        response: {
          status: 400,
          data: { detail: 'New password and confirmation password do not match.' },
        },
      };
    }

    const storedInterns = getStore('interns', Object.values(INITIAL_USERS).filter(u => u.role === 'INTERN'));
    const target = storedInterns.find(
      (i) => i.id === activeUser?.id || i.username === activeUser?.username
    );

    if (target) {
      if (currentPassword && target.password_hash && hashCredentialSync(currentPassword) !== target.password_hash) {
        throw {
          response: {
            status: 400,
            data: { detail: 'Current temporary password is incorrect.' },
          },
        };
      }
      const tempPattern = generateTemporaryPassword(
        target.full_name || target.username,
        target.course_code || 'INT01'
      );
      if (newPassword.toLowerCase() === tempPattern.toLowerCase() || (currentPassword && newPassword === currentPassword)) {
        throw {
          response: {
            status: 400,
            data: { detail: 'For security, your permanent password must be different from your temporary initial password.' },
          },
        };
      }
      target.password_hash = hashCredentialSync(newPassword);
      target.must_change_password = false;
      target.mustChangePassword = false;
      setStore('interns', storedInterns);
      const { password_hash, ...safeTarget } = target;
      localStorage.setItem('portal_user', JSON.stringify(safeTarget));
      return {
        status: 'password_changed',
        must_change_password: false,
        mustChangePassword: false,
        user: safeTarget,
      };
    }

    const updatedActive = { ...(activeUser || {}), must_change_password: false, mustChangePassword: false };
    localStorage.setItem('portal_user', JSON.stringify(updatedActive));
    return {
      status: 'password_changed',
      must_change_password: false,
      mustChangePassword: false,
      user: updatedActive,
    };
  }

  // 2. Auth Me
  if (cleanUrl === '/auth/me') {
    if (activeUser) return activeUser;
    return INITIAL_USERS.hr_manager;
  }

  // 3. HR Dashboard
  if (cleanUrl === '/hr/dashboard') {
    const certs = getStore('certificates', INITIAL_CERTIFICATES);
    const pendingCerts = certs.filter(c => c.status === 'PENDING');
    const mentors = getStore('mentors', Object.values(INITIAL_USERS).filter(u => u.role === 'MENTOR'));
    const interns = getStore('interns', Object.values(INITIAL_USERS).filter(u => u.role === 'INTERN'));
    const assignments = getStore('assignments', INITIAL_ASSIGNMENTS);

    return {
      kpis: {
        total_mentors: mentors.length,
        total_interns: interns.length,
        active_interns: interns.filter(i => i.is_active_intern).length,
        interns_without_mentors: interns.filter(i => !i.assigned_mentor).length,
        total_projects_assigned: assignments.length,
        completed_projects: assignments.filter(a => a.status === 'COMPLETED').length,
        pending_projects: assignments.filter(a => ['ASSIGNED', 'IN_PROGRESS', 'SUBMITTED'].includes(a.status)).length,
        overdue_projects: assignments.filter(a => a.status === 'OVERDUE').length,
        pending_certificate_approvals: pendingCerts.length,
      },
      pending_certificates: pendingCerts,
    };
  }

  // 4. HR Mentors (Add, View, Update, Delete)
  if (cleanUrl === '/hr/mentors') {
    const current = getStore('mentors', Object.values(INITIAL_USERS).filter(u => u.role === 'MENTOR'));
    if (method.toLowerCase() === 'post') {
      const newM = {
        id: Date.now(),
        ...parsedData,
        full_name: `${parsedData.first_name || ''} ${parsedData.last_name || ''}`.trim() || parsedData.username,
        role: 'MENTOR',
        assigned_intern_count: 0,
      };
      current.push(newM);
      setStore('mentors', current);
      return newM;
    }
    return current;
  }

  if (cleanUrl.match(/\/hr\/mentors\/\d+/)) {
    const mentorId = parseInt(cleanUrl.split('/')[3]);
    const current = getStore('mentors', Object.values(INITIAL_USERS).filter(u => u.role === 'MENTOR'));
    if (method.toLowerCase() === 'get') {
      return current.find(m => m.id === mentorId) || current[0];
    }
    if (method.toLowerCase() === 'put' || method.toLowerCase() === 'patch') {
      const target = current.find(m => m.id === mentorId);
      if (target) {
        Object.assign(target, parsedData);
        target.full_name = `${target.first_name || ''} ${target.last_name || ''}`.trim() || target.username;
        setStore('mentors', current);
        // Update assigned_mentor_name on any interns linked to this mentor
        const interns = getStore('interns', Object.values(INITIAL_USERS).filter(u => u.role === 'INTERN'));
        interns.forEach(i => {
          if (i.assigned_mentor === mentorId) i.assigned_mentor_name = target.full_name;
        });
        setStore('interns', interns);
      }
      return target || { status: 'updated' };
    }
    if (method.toLowerCase() === 'delete') {
      const filtered = current.filter(m => m.id !== mentorId);
      setStore('mentors', filtered);
      // Unassign interns that belonged to the deleted mentor
      const interns = getStore('interns', Object.values(INITIAL_USERS).filter(u => u.role === 'INTERN'));
      interns.forEach(i => {
        if (i.assigned_mentor === mentorId) {
          i.assigned_mentor = null;
          i.assigned_mentor_name = null;
        }
      });
      setStore('interns', interns);
      return { status: 'deleted' };
    }
  }

  // 5. HR Interns (Preview Credentials, Add, View, Edit, Delete, Reset Password, Toggle Active, Change Status)
  if (cleanUrl === '/hr/interns/preview-credentials' && method.toLowerCase() === 'post') {
    const current = getStore('interns', Object.values(INITIAL_USERS).filter(u => u.role === 'INTERN'));
    const fullName = (
      parsedData.full_name ||
      parsedData.fullName ||
      `${parsedData.first_name || ''} ${parsedData.last_name || ''}`
    ).trim();
    const courseName = (parsedData.course_name || parsedData.courseName || parsedData.course || '').trim();
    const courseCode = (parsedData.course_code || parsedData.courseCode || 'INT01').trim();
    const existingUsernames = current.map(i => i.username);
    const username = generateUniqueInternUsername(fullName || 'Intern', existingUsernames);
    const temporary_password = generateTemporaryPassword(fullName || 'Intern', courseCode);
    return {
      full_name: fullName,
      course_name: courseName,
      course_code: courseCode,
      username,
      temporary_password,
      must_change_password: true,
    };
  }

  if (cleanUrl === '/hr/interns') {
    const current = getStore('interns', Object.values(INITIAL_USERS).filter(u => u.role === 'INTERN'));
    if (method.toLowerCase() === 'post') {
      const emailCheck = (parsedData.email || '').trim().toLowerCase();
      if (emailCheck && current.some(i => (i.email || '').toLowerCase() === emailCheck)) {
        throw {
          response: {
            status: 400,
            data: {
              email: ['An intern account with this email address already exists.'],
              detail: 'An intern account with this email address already exists.',
            },
          },
        };
      }
      const mentors = getStore('mentors', Object.values(INITIAL_USERS).filter(u => u.role === 'MENTOR'));
      const mId = parsedData.assigned_mentor || parsedData.mentor_id ? parseInt(parsedData.assigned_mentor || parsedData.mentor_id) : null;
      const mObj = mentors.find(m => m.id === mId);
      const rawFull = (
        parsedData.full_name ||
        parsedData.fullName ||
        `${parsedData.first_name || ''} ${parsedData.last_name || ''}`
      ).trim();
      const parts = rawFull.split(' ');
      const firstName = parsedData.first_name || parts[0] || 'Intern';
      const lastName = parsedData.last_name || parts.slice(1).join(' ') || '';
      const nextNum = current.length + 1;
      const statusVal = parsedData.status || parsedData.intern_status || 'Active';
      const courseVal = parsedData.course_name || parsedData.courseName || parsedData.course || parsedData.education_qualification || '';
      const courseCodeVal = (parsedData.course_code || parsedData.courseCode || 'INT01').trim();
      const batchVal = parsedData.batch || 'Batch 2026-A';
      const joiningDateVal = parsedData.joining_date || parsedData.joiningDate || parsedData.start_date || new Date().toISOString().split('T')[0];
      const deptVal = parsedData.department_name || parsedData.department || 'Data Analytics';
      const sourceVal = parsedData.source || 'Direct DatGUC';
      const isBeatDA = isSpecialBeatDataAnalytics(deptVal, sourceVal);
      if (isBeatDA && parsedData.duration && !['4 Months', '4 Month', '4', '16 weeks', '12 weeks'].includes(String(parsedData.duration).trim())) {
        throw {
          response: {
            status: 400,
            data: { detail: 'For Data Analytics + BEAT interns, total duration must be exactly 4 Months.' },
          },
        };
      }
      const durationVal = isBeatDA
        ? '4 Months'
        : parsedData.duration ||
          parsedData.internship_duration ||
          calculateDuration(joiningDateVal, parsedData.end_date) ||
          '2 Months';

      const existingUsernames = current.map(i => i.username);
      const autoUsername = generateUniqueInternUsername(rawFull || parsedData.username || `intern.${nextNum}`, existingUsernames);
      const tempPassword = generateTemporaryPassword(rawFull || autoUsername, courseCodeVal);
      const passwordHash = hashCredentialSync(parsedData.password || tempPassword);

      const { password, ...restData } = parsedData;
      const newI = {
        id: Date.now(),
        intern_code: parsedData.intern_code || `INT-2026-${String(nextNum).padStart(4, '0')}`,
        ...restData,
        username: autoUsername,
        first_name: firstName,
        last_name: lastName,
        full_name: rawFull || autoUsername,
        fullName: rawFull || autoUsername,
        course: courseVal,
        course_name: courseVal,
        courseName: courseVal,
        course_code: courseCodeVal,
        courseCode: courseCodeVal,
        batch: batchVal,
        joining_date: joiningDateVal,
        joiningDate: joiningDateVal,
        start_date: joiningDateVal,
        education_qualification: courseVal,
        department: deptVal,
        department_name: deptVal,
        internship_role: parsedData.internship_role || courseVal || 'Data Analytics Intern',
        duration: durationVal,
        internship_duration: durationVal,
        assigned_mentor: mId,
        assigned_mentor_name: mObj ? (mObj.full_name || mObj.username) : null,
        hr_contact: parsedData.hr_contact || 2,
        hr_contact_name: parsedData.hr_contact_name || 'Sarah Connor',
        status: statusVal,
        intern_status: statusVal,
        role: 'INTERN',
        must_change_password: true,
        mustChangePassword: true,
        password_hash: passwordHash,
        is_active_intern: !['Inactive', 'Terminated', 'Completed'].includes(statusVal),
        created_at: new Date().toISOString(),
      };
      current.unshift(newI);
      setStore('interns', current);
      const { password_hash, ...safeIntern } = newI;
      return {
        ...safeIntern,
        generated_credentials: {
          username: autoUsername,
          temporary_password: tempPassword,
          must_change_password: true,
        },
      };
    }
    return current.map(({ password_hash, ...safe }) => safe);
  }

  // 5b. Reset Intern Temporary Password
  if (cleanUrl.match(/\/hr\/interns\/\d+\/reset-password/)) {
    const internId = parseInt(cleanUrl.split('/')[3]);
    const current = getStore('interns', Object.values(INITIAL_USERS).filter(u => u.role === 'INTERN'));
    const target = current.find(i => i.id === internId);
    if (target) {
      const fullName = target.full_name || `${target.first_name || ''} ${target.last_name || ''}`.trim() || target.username;
      const code = parsedData?.course_code || target.course_code || target.courseCode || 'INT01';
      const tempPassword = generateTemporaryPassword(fullName, code);
      target.password_hash = hashCredentialSync(tempPassword);
      target.must_change_password = true;
      target.mustChangePassword = true;
      setStore('interns', current);
      const { password_hash, ...safeTarget } = target;
      return {
        status: 'password_reset',
        username: target.username,
        temporary_password: tempPassword,
        must_change_password: true,
        user: safeTarget,
      };
    }
  }

  // 5c. Toggle Intern Active / Inactive Status
  if (cleanUrl.match(/\/hr\/interns\/\d+\/toggle-active/)) {
    const internId = parseInt(cleanUrl.split('/')[3]);
    const current = getStore('interns', Object.values(INITIAL_USERS).filter(u => u.role === 'INTERN'));
    const target = current.find(i => i.id === internId);
    if (target) {
      const reqStatus = (parsedData?.status || '').trim();
      const nextStatus =
        reqStatus.toLowerCase() === 'active'
          ? 'Active'
          : reqStatus.toLowerCase() === 'inactive'
          ? 'Inactive'
          : target.status === 'Active'
          ? 'Inactive'
          : 'Active';
      target.status = nextStatus;
      target.intern_status = nextStatus;
      target.is_active_intern = nextStatus === 'Active';
      setStore('interns', current);
      const { password_hash, ...safeTarget } = target;
      return safeTarget;
    }
  }

  // 5d. Change Intern Status
  if (cleanUrl.match(/\/hr\/interns\/\d+\/change-status/)) {
    const internId = parseInt(cleanUrl.split('/')[3]);
    const current = getStore('interns', Object.values(INITIAL_USERS).filter(u => u.role === 'INTERN'));
    const target = current.find(i => i.id === internId);
    if (target) {
      target.status = parsedData.status || 'Active';
      target.intern_status = target.status;
      target.is_active_intern = !['Inactive', 'Terminated', 'Completed'].includes(target.status);
      setStore('interns', current);
      const { password_hash, ...safeTarget } = target;
      return safeTarget;
    }
  }

  // 6. Assign Mentor
  if (cleanUrl.match(/\/hr\/interns\/\d+\/assign-mentor/)) {
    const internId = parseInt(cleanUrl.split('/')[3]);
    const current = getStore('interns', Object.values(INITIAL_USERS).filter(u => u.role === 'INTERN'));
    const target = current.find(i => i.id === internId);
    if (target) {
      target.assigned_mentor = parsedData.mentor_id;
      const mentors = getStore('mentors', Object.values(INITIAL_USERS).filter(u => u.role === 'MENTOR'));
      const m = mentors.find(m => m.id === parsedData.mentor_id);
      target.assigned_mentor_name = m ? (m.full_name || m.username) : null;
      setStore('interns', current);
      return target;
    }
  }

  // 6b. View, Edit (PATCH/PUT), Delete individual Intern
  if (cleanUrl.match(/^\/hr\/interns\/\d+$/)) {
    const internId = parseInt(cleanUrl.split('/')[3]);
    const current = getStore('interns', Object.values(INITIAL_USERS).filter(u => u.role === 'INTERN'));
    if (method.toLowerCase() === 'get') {
      return current.find(i => i.id === internId) || current[0];
    }
    if (method.toLowerCase() === 'patch' || method.toLowerCase() === 'put') {
      const target = current.find(i => i.id === internId);
      if (target) {
        const mentors = getStore('mentors', Object.values(INITIAL_USERS).filter(u => u.role === 'MENTOR'));
        Object.assign(target, parsedData);
        if (parsedData.full_name && !parsedData.first_name) {
          const pts = parsedData.full_name.trim().split(' ');
          target.first_name = pts[0] || '';
          target.last_name = pts.slice(1).join(' ') || '';
        }
        target.full_name = target.full_name || `${target.first_name || ''} ${target.last_name || ''}`.trim() || target.username;
        if (parsedData.course) target.education_qualification = parsedData.course;
        if (parsedData.department) target.department_name = parsedData.department;
        if (parsedData.status) target.intern_status = parsedData.status;
        if (parsedData.start_date || parsedData.end_date) {
          target.internship_duration = calculateDuration(target.start_date, target.end_date) || target.internship_duration;
        }
        if ('assigned_mentor' in parsedData) {
          const mId = parsedData.assigned_mentor ? parseInt(parsedData.assigned_mentor) : null;
          target.assigned_mentor = mId;
          const mObj = mentors.find(m => m.id === mId);
          target.assigned_mentor_name = mObj ? (mObj.full_name || mObj.username) : null;
        }
        setStore('interns', current);
      }
      return target || { status: 'updated' };
    }
    if (method.toLowerCase() === 'delete') {
      const filtered = current.filter(i => i.id !== internId);
      setStore('interns', filtered);
      // Clean up related assignments in demo store
      const assignments = getStore('assignments', INITIAL_ASSIGNMENTS).filter(a => a.intern !== internId);
      setStore('assignments', assignments);
      return { status: 'deleted' };
    }
  }

  // 7. Certificates
  if (cleanUrl === '/hr/certificates' || cleanUrl === '/intern/certificate') {
    if (method.toLowerCase() === 'post') {
      const certs = getStore('certificates', INITIAL_CERTIFICATES);
      const newC = {
        id: Date.now(),
        intern: activeUser?.id || 4,
        intern_name: activeUser?.full_name || 'Emma Watson',
        intern_email: activeUser?.email || 'emma.watson@example.com',
        status: 'PENDING',
        completed_projects_count: 2,
        request_date: new Date().toISOString(),
      };
      certs.unshift(newC);
      setStore('certificates', certs);
      return newC;
    }
    return getStore('certificates', INITIAL_CERTIFICATES);
  }

  // Certificate approve / reject
  if (cleanUrl.match(/\/hr\/certificates\/\d+\/approve/)) {
    const certId = parseInt(cleanUrl.split('/')[3]);
    const certs = getStore('certificates', INITIAL_CERTIFICATES);
    const target = certs.find(c => c.id === certId);
    if (target) {
      target.status = 'APPROVED';
      target.approved_by_name = activeUser?.full_name || 'Sarah Connor';
      target.approval_date = new Date().toISOString();
      target.certificate_number = `CERT-VERCEL-${Math.random().toString(36).substr(2, 6).toUpperCase()}`;
      target.certificate_file = '#';
      setStore('certificates', certs);
      return target;
    }
  }

  if (cleanUrl.match(/\/hr\/certificates\/\d+\/reject/)) {
    const certId = parseInt(cleanUrl.split('/')[3]);
    const certs = getStore('certificates', INITIAL_CERTIFICATES);
    const target = certs.find(c => c.id === certId);
    if (target) {
      target.status = 'REJECTED';
      target.rejection_reason = parsedData?.reason || 'Requirements not yet met';
      setStore('certificates', certs);
      return target;
    }
  }

  // 8. Mentor Dashboard
  if (cleanUrl === '/mentor/dashboard') {
    const assignments = getStore('assignments', INITIAL_ASSIGNMENTS);
    return {
      kpis: {
        total_assigned_interns: 2,
        active_interns: 2,
        total_projects_assigned: assignments.length,
        completed_projects: assignments.filter(a => a.status === 'COMPLETED').length,
        pending_projects: assignments.filter(a => ['ASSIGNED', 'IN_PROGRESS'].includes(a.status)).length,
        overdue_projects: assignments.filter(a => a.status === 'OVERDUE').length,
        projects_awaiting_evaluation: assignments.filter(a => a.status === 'SUBMITTED').length,
        upcoming_presentations: 1,
      },
    };
  }

  // 9. Mentor Projects
  if (cleanUrl === '/mentor/projects') {
    if (method.toLowerCase() === 'post') {
      const projs = getStore('projects', INITIAL_PROJECTS);
      const newP = {
        id: Date.now(),
        title: parsedData?.title || 'New Project',
        department: parsedData?.department || 'Data Analytics',
        project_duration: parsedData?.project_duration || '1 Month',
        duration_months: parseInt(parsedData?.duration_months) || 1,
        tools_used: typeof parsedData?.tools_used === 'string' ? JSON.parse(parsedData.tools_used) : (parsedData?.tools_used || ['Python']),
        instructions: parsedData?.instructions || '',
        data_source_type: parsedData?.data_source_type || 'DATABASE',
        data_source_description: parsedData?.data_source_description || '',
        created_by: activeUser?.id || 3,
        created_by_name: activeUser?.full_name || 'David Miller',
        active_assignments_count: 0,
        created_at: new Date().toISOString(),
      };
      projs.unshift(newP);
      setStore('projects', projs);
      return newP;
    }
    return getStore('projects', INITIAL_PROJECTS);
  }

  if (cleanUrl.match(/\/mentor\/projects\/\d+/)) {
    const projId = parseInt(cleanUrl.split('/')[3]);
    const projs = getStore('projects', INITIAL_PROJECTS);
    if (method.toLowerCase() === 'patch' || method.toLowerCase() === 'put') {
      const target = projs.find(p => p.id === projId);
      if (target) {
        Object.assign(target, parsedData);
        if (typeof parsedData?.tools_used === 'string') {
          try { target.tools_used = JSON.parse(parsedData.tools_used); } catch {}
        }
        setStore('projects', projs);
      }
      return target || { status: 'updated' };
    }
    if (method.toLowerCase() === 'delete') {
      const filtered = projs.filter(p => p.id !== projId);
      setStore('projects', filtered);
      return { status: 'deleted' };
    }
  }

  // 10. Mentor Interns
  if (cleanUrl === '/mentor/interns') {
    const allInterns = getStore('interns', Object.values(INITIAL_USERS).filter(u => u.role === 'INTERN'));
    if (activeUser?.role === 'ADMIN') return allInterns;
    const mentorId = activeUser?.id || 3;
    const assigned = allInterns.filter(i => Number(i.assigned_mentor) === Number(mentorId));
    return assigned.length > 0 ? assigned : allInterns.filter(i => i.assigned_mentor);
  }

  if (cleanUrl.match(/\/mentor\/interns\/\d+\/notes/)) {
    const internId = parseInt(cleanUrl.split('/')[3]);
    const notes = getStore('mentor_notes', [
      {
        id: 1,
        intern: 4,
        mentor_name: 'David Miller',
        content: 'Strong SQL cohort query modeling and clear executive presentation.',
        created_at: new Date(Date.now() - 86400000).toISOString(),
      },
    ]);
    if (method.toLowerCase() === 'post') {
      const n = {
        id: Date.now(),
        intern: internId,
        mentor_name: activeUser?.full_name || 'David Miller',
        content: parsedData.content,
        created_at: new Date().toISOString(),
      };
      notes.unshift(n);
      setStore('mentor_notes', notes);
      return n;
    }
    return notes.filter(n => n.intern === internId);
  }

  if (cleanUrl.match(/\/mentor\/interns\/\d+\/complete-internship/)) {
    const internId = parseInt(cleanUrl.split('/')[3]);
    const allInterns = getStore('interns', Object.values(INITIAL_USERS).filter(u => u.role === 'INTERN'));
    const intern = allInterns.find(i => i.id === internId) || INITIAL_USERS.intern_emma;
    intern.internship_completed = true;
    setStore('interns', allInterns);

    const certs = getStore('certificates', INITIAL_CERTIFICATES);
    const existing = certs.find(c => c.intern === internId && ['PENDING', 'APPROVED'].includes(c.status));
    if (!existing) {
      const assignments = getStore('assignments', INITIAL_ASSIGNMENTS).filter(a => a.intern === internId && a.status === 'COMPLETED');
      certs.unshift({
        id: Date.now(),
        intern: internId,
        intern_name: intern.full_name || intern.username,
        intern_email: intern.email,
        status: 'PENDING',
        completed_projects_count: assignments.length || 1,
        request_date: new Date().toISOString(),
      });
      setStore('certificates', certs);
    }
    return { status: 'internship_completed', certificate_requested: true };
  }

  if (cleanUrl.match(/\/mentor\/interns\/\d+/)) {
    const internId = parseInt(cleanUrl.split('/')[3]);
    const allInterns = getStore('interns', Object.values(INITIAL_USERS).filter(u => u.role === 'INTERN'));
    const intern = allInterns.find(i => i.id === internId) || Object.values(INITIAL_USERS).find(i => i.id === internId) || INITIAL_USERS.intern_emma;
    const assignments = getStore('assignments', INITIAL_ASSIGNMENTS).filter(a => a.intern === internId);
    const presentations = getStore('presentations', INITIAL_PRESENTATIONS).filter(p => p.intern === internId);
    const notes = getStore('mentor_notes', [
      {
        id: 1,
        intern: 4,
        mentor_name: 'David Miller',
        content: 'Strong SQL cohort query modeling and clear executive presentation.',
        created_at: new Date(Date.now() - 86400000).toISOString(),
      },
    ]).filter(n => n.intern === internId);
    const certs = getStore('certificates', INITIAL_CERTIFICATES).filter(c => c.intern === internId);
    return { intern, assignments, presentations, notes, certificate: certs[0] || null };
  }

  // 11. Mentor Assignments
  if (cleanUrl === '/mentor/assignments' || cleanUrl === '/intern/assignments') {
    if (method.toLowerCase() === 'post') {
      const current = getStore('assignments', INITIAL_ASSIGNMENTS);
      const projs = getStore('projects', INITIAL_PROJECTS);
      const proj = projs.find(p => p.id === parseInt(parsedData?.project)) || projs[0];
      const intern = Object.values(INITIAL_USERS).find(i => i.id === parseInt(parsedData?.intern)) || INITIAL_USERS.intern_john;

      const newA = {
        id: Date.now(),
        project: proj.id,
        project_title: proj.title,
        project_details: proj,
        intern: intern.id,
        intern_name: intern.full_name,
        intern_email: intern.email,
        mentor: activeUser?.id || 3,
        mentor_name: activeUser?.full_name || 'David Miller',
        assigned_date: parsedData?.assigned_date || new Date().toISOString().split('T')[0],
        due_date: parsedData?.due_date || new Date(Date.now() + 7 * 86400000).toISOString().split('T')[0],
        status: 'ASSIGNED',
        score: null,
        evaluation_notes: '',
        submission_notes: '',
      };
      current.unshift(newA);
      setStore('assignments', current);
      return newA;
    }
    return getStore('assignments', INITIAL_ASSIGNMENTS);
  }

  // Evaluate assignment
  if (cleanUrl.match(/\/mentor\/assignments\/\d+\/evaluate/)) {
    const aId = parseInt(cleanUrl.split('/')[3]);
    const current = getStore('assignments', INITIAL_ASSIGNMENTS);
    const target = current.find(a => a.id === aId);
    if (target) {
      target.score = parsedData?.score;
      target.evaluation_notes = parsedData?.evaluation_notes;
      target.status = parsedData?.mark_completed ? 'COMPLETED' : parsedData?.request_revision ? 'REVISION_REQUIRED' : 'UNDER_REVIEW';
      target.evaluated_at = new Date().toISOString();
      setStore('assignments', current);
      return target;
    }
  }

  // Intern submit
  if (cleanUrl.match(/\/intern\/assignments\/\d+\/submit/)) {
    const aId = parseInt(cleanUrl.split('/')[3]);
    const current = getStore('assignments', INITIAL_ASSIGNMENTS);
    const target = current.find(a => a.id === aId);
    if (target) {
      target.status = 'SUBMITTED';
      target.submission_notes = parsedData?.submission_notes || 'Submitted deliverable';
      target.submitted_at = new Date().toISOString();
      setStore('assignments', current);
      return target;
    }
  }

  // 12. Extensions
  if (cleanUrl === '/mentor/extensions' || cleanUrl === '/intern/extensions') {
    if (method.toLowerCase() === 'post') {
      const current = getStore('extensions', INITIAL_EXTENSIONS);
      const newE = {
        id: Date.now(),
        assignment: parsedData?.assignment,
        project_title: 'Assigned Project',
        current_due_date: new Date().toISOString().split('T')[0],
        intern: activeUser?.id || 5,
        intern_name: activeUser?.full_name || 'John Doe',
        reason: parsedData?.reason,
        requested_date: parsedData?.requested_date,
        status: 'PENDING',
        created_at: new Date().toISOString(),
      };
      current.unshift(newE);
      setStore('extensions', current);
      return newE;
    }
    return getStore('extensions', INITIAL_EXTENSIONS);
  }

  if (cleanUrl.match(/\/mentor\/extensions\/\d+\/respond/)) {
    const extId = parseInt(cleanUrl.split('/')[3]);
    const current = getStore('extensions', INITIAL_EXTENSIONS);
    const target = current.find(e => e.id === extId);
    if (target) {
      target.status = parsedData?.status;
      target.mentor_notes = parsedData?.mentor_notes;
      setStore('extensions', current);
      return target;
    }
  }

  // 13. Presentations
  if (cleanUrl === '/mentor/presentations' || cleanUrl === '/intern/presentations') {
    if (method.toLowerCase() === 'post') {
      const current = getStore('presentations', INITIAL_PRESENTATIONS);
      const projs = getStore('projects', INITIAL_PROJECTS);
      const proj = projs.find(p => p.id === parseInt(parsedData?.project)) || projs[0];
      const intern = Object.values(INITIAL_USERS).find(i => i.id === parseInt(parsedData?.intern)) || INITIAL_USERS.intern_emma;

      const newP = {
        id: Date.now(),
        project: proj.id,
        project_title: proj.title,
        intern: intern.id,
        intern_name: intern.full_name,
        mentor: activeUser?.id || 3,
        mentor_name: activeUser?.full_name || 'David Miller',
        presentation_date: parsedData?.presentation_date,
        presentation_time: parsedData?.presentation_time,
        google_meet_link: parsedData?.google_meet_link || 'https://meet.google.com/new',
        status: 'SCHEDULED',
        notes: parsedData?.notes || '',
      };
      current.unshift(newP);
      setStore('presentations', current);
      return newP;
    }
    return getStore('presentations', INITIAL_PRESENTATIONS);
  }

  if (cleanUrl.match(/\/mentor\/presentations\/\d+/)) {
    const presId = parseInt(cleanUrl.split('/')[3]);
    const current = getStore('presentations', INITIAL_PRESENTATIONS);
    if (method.toLowerCase() === 'patch' || method.toLowerCase() === 'put') {
      const target = current.find(p => p.id === presId);
      if (target) {
        Object.assign(target, parsedData);
        if (parsedData?.project) {
          const projs = getStore('projects', INITIAL_PROJECTS);
          const proj = projs.find(pr => pr.id === parseInt(parsedData.project));
          if (proj) target.project_title = proj.title;
        }
        if (parsedData?.intern) {
          const allInterns = getStore('interns', Object.values(INITIAL_USERS).filter(u => u.role === 'INTERN'));
          const intr = allInterns.find(i => i.id === parseInt(parsedData.intern));
          if (intr) target.intern_name = intr.full_name || intr.username;
        }
        setStore('presentations', current);
      }
      return target || { status: 'updated' };
    }
  }

  // 14. Intern Profile
  if (cleanUrl === '/intern/profile') {
    const intern = activeUser || INITIAL_USERS.intern_emma;
    const assignments = getStore('assignments', INITIAL_ASSIGNMENTS).filter(a => a.intern === intern.id);
    const presentations = getStore('presentations', INITIAL_PRESENTATIONS).filter(p => p.intern === intern.id);
    const certs = getStore('certificates', INITIAL_CERTIFICATES).filter(c => c.intern === intern.id);

    return {
      user: intern,
      summary: {
        total_assigned: assignments.length,
        completed: assignments.filter(a => a.status === 'COMPLETED').length,
        in_progress: assignments.filter(a => ['ASSIGNED', 'IN_PROGRESS'].includes(a.status)).length,
        submitted: assignments.filter(a => a.status === 'SUBMITTED').length,
        average_score: 94.5,
        completion_percentage: 100,
      },
      assignments,
      presentations,
      certificate: certs[0] || null,
    };
  }

  // 15. Notifications
  if (cleanUrl === '/notifications' || cleanUrl === '/notifications/') {
    return getStore('notifications', INITIAL_NOTIFICATIONS);
  }
  if (cleanUrl === '/notifications/mark-all-read' || cleanUrl === '/notifications/mark-all-read/') {
    const notifs = getStore('notifications', INITIAL_NOTIFICATIONS);
    notifs.forEach(n => (n.is_read = true));
    setStore('notifications', notifs);
    return { status: 'all marked as read' };
  }
  // Mark individual notification as read
  if (cleanUrl.match(/\/notifications\/\d+\/mark-read/)) {
    const notifId = parseInt(cleanUrl.split('/')[2]);
    const notifs = getStore('notifications', INITIAL_NOTIFICATIONS);
    const target = notifs.find(n => n.id === notifId);
    if (target) { target.is_read = true; setStore('notifications', notifs); }
    return { status: 'marked as read' };
  }

  // 16. Admin Dashboard
  if (cleanUrl === '/admin/dashboard') {
    const mentors = getStore('mentors', Object.values(INITIAL_USERS).filter(u => u.role === 'MENTOR'));
    const interns = getStore('interns', Object.values(INITIAL_USERS).filter(u => u.role === 'INTERN'));
    const projects = getStore('projects', INITIAL_PROJECTS);
    const assignments = getStore('assignments', INITIAL_ASSIGNMENTS);
    const certs = getStore('certificates', INITIAL_CERTIFICATES);

    return {
      kpis: {
        total_hr: 1,
        total_mentors: mentors.length,
        total_interns: interns.length,
        active_internships: interns.filter(i => i.is_active_intern).length,
        completed_internships: certs.filter(c => c.status === 'APPROVED').length + 1,
        total_projects: projects.length,
        total_assignments: assignments.length,
        completed_assignments: assignments.filter(a => a.status === 'COMPLETED').length,
        pending_certificates: certs.filter(c => c.status === 'PENDING').length,
        avg_score: 94.5,
      },
      status_breakdown: [
        { name: 'Completed', value: assignments.filter(a => a.status === 'COMPLETED').length },
        { name: 'Submitted / Review', value: assignments.filter(a => ['SUBMITTED', 'UNDER_REVIEW', 'RESUBMITTED'].includes(a.status)).length },
        { name: 'In Progress / Assigned', value: assignments.filter(a => ['ASSIGNED', 'IN_PROGRESS'].includes(a.status)).length },
        { name: 'Revision Required', value: assignments.filter(a => a.status === 'REVISION_REQUIRED').length },
        { name: 'Overdue', value: assignments.filter(a => a.status === 'OVERDUE').length },
      ],
    };
  }

  // 17. Admin Staff (HR & Mentors)
  if (cleanUrl === '/admin/staff') {
    const defaultStaff = [
      INITIAL_USERS.hr_manager,
      INITIAL_USERS.lead_mentor,
      {
        id: 302,
        username: 'noah_mentor',
        email: 'noah.mentor@portal.example.com',
        first_name: 'Noah',
        last_name: 'Mentor',
        full_name: 'Noah Mentor',
        role: 'MENTOR',
        phone: '+91 90000 00002',
        work_start_time: '10:00',
        work_end_time: '18:30',
        assigned_intern_count: 1,
        is_active: true,
      },
    ];
    if (method.toLowerCase() === 'post') {
      const staff = getStore('admin_staff', defaultStaff);
      const newStaff = {
        id: Date.now(),
        ...parsedData,
        username: parsedData.email,
        full_name: parsedData.name,
        assigned_intern_count: 0,
        is_active: true,
      };
      staff.unshift(newStaff);
      setStore('admin_staff', staff);
      const logs = getStore('activity_logs', []);
      logs.unshift({
        id: Date.now(),
        actor: activeUser?.username || 'admin',
        role: 'ADMIN',
        action: 'USER_CREATED',
        entity: `User (${parsedData.role})`,
        metadata: parsedData.email,
        created_at: new Date().toISOString(),
      });
      setStore('activity_logs', logs);
      return { ...newStaff, temp_password: `Beat#${Math.random().toString(36).slice(2, 8)}A1` };
    }
    if (method.toLowerCase() === 'patch') {
      const staff = getStore('admin_staff', defaultStaff);
      const target = staff.find(s => s.id === parsedData.id);
      if (target) {
        Object.assign(target, parsedData);
        if (parsedData.name) target.full_name = parsedData.name;
        setStore('admin_staff', staff);
      }
      return target || { status: 'updated' };
    }
    return getStore('admin_staff', defaultStaff);
  }

  // 18. Admin Cross-Mentor Access Grants
  if (cleanUrl === '/admin/grants') {
    const defaultGrants = [
      {
        id: 1,
        owner_id: 3,
        owner_name: 'David Miller (mentor@portal.example.com)',
        grantee_id: 302,
        grantee_name: 'Noah Mentor (noah.mentor@portal.example.com)',
        created_at: new Date(Date.now() - 86400000).toISOString(),
      },
    ];
    if (method.toLowerCase() === 'post') {
      const grants = getStore('admin_grants', defaultGrants);
      const g = {
        id: Date.now(),
        owner_id: parsedData.owner_id,
        owner_name: parsedData.owner_name,
        grantee_id: parsedData.grantee_id,
        grantee_name: parsedData.grantee_name,
        created_at: new Date().toISOString(),
      };
      grants.unshift(g);
      setStore('admin_grants', grants);
      return g;
    }
    if (method.toLowerCase() === 'delete') {
      const grants = getStore('admin_grants', defaultGrants).filter(g => g.id !== parsedData.id);
      setStore('admin_grants', grants);
      return { status: 'revoked' };
    }
    return getStore('admin_grants', defaultGrants);
  }

  // 19. Admin Certificate Template
  if (cleanUrl === '/admin/template') {
    const defaultTpl = {
      organisation: 'Beat Education',
      programTitle: 'Data Analytics Internship Program',
      bodyText: 'has successfully completed the internship program',
      signatoryName: 'Authorised Signatory',
      signatoryTitle: 'Program Director',
      accentColor: '#4B3A9B',
    };
    if (method.toLowerCase() === 'put' || method.toLowerCase() === 'post') {
      setStore('cert_template', parsedData);
      return parsedData;
    }
    return getStore('cert_template', defaultTpl);
  }

  // 20. Admin Activity Logs
  if (cleanUrl === '/admin/logs') {
    const defaultLogs = [
      { id: 1, actor: 'admin', role: 'ADMIN', action: 'DATABASE_SEEDED', entity: 'System', metadata: '5 interns, 2 mentors, 2 projects', created_at: new Date(Date.now() - 7200000).toISOString() },
      { id: 2, actor: 'hr_manager', role: 'HR', action: 'INTERN_REGISTERED', entity: 'InternProfile #4', metadata: 'emma.watson@example.com', created_at: new Date(Date.now() - 5400000).toISOString() },
      { id: 3, actor: 'hr_manager', role: 'HR', action: 'MENTOR_ASSIGNED', entity: 'InternProfile #4', metadata: 'Assigned to David Miller', created_at: new Date(Date.now() - 5000000).toISOString() },
      { id: 4, actor: 'lead_mentor', role: 'MENTOR', action: 'PROJECT_ASSIGNED', entity: 'ProjectAssignment #101', metadata: 'Financial Portfolio Risk & Monte Carlo Stress Testing', created_at: new Date(Date.now() - 3600000).toISOString() },
      { id: 5, actor: 'intern_emma', role: 'INTERN', action: 'PROJECT_SUBMITTED', entity: 'Submission v1', metadata: 'Assignment #101', created_at: new Date(Date.now() - 2400000).toISOString() },
      { id: 6, actor: 'lead_mentor', role: 'MENTOR', action: 'ASSIGNMENT_EVALUATED_COMPLETED', entity: 'Evaluation #1', metadata: 'Score: 94.5/100', created_at: new Date(Date.now() - 1800000).toISOString() },
      { id: 7, actor: 'lead_mentor', role: 'MENTOR', action: 'INTERNSHIP_COMPLETED', entity: 'Internship #1', metadata: 'CertificateRequest generated (PENDING)', created_at: new Date(Date.now() - 1200000).toISOString() },
    ];
    return getStore('activity_logs', defaultLogs);
  }

  // 21. Website Branding & Dynamic Theme Customization
  const DEFAULT_BRANDING = {
    id: 1,
    site_name: 'Beat Internship Portal',
    primary_logo: '/beat-logo.png',
    dark_logo: '/beat-logo.png',
    light_logo: '/beat-logo.png',
    mobile_logo: '/beat-logo.png',
    favicon: '/beat-logo.png',
    updated_by: 'admin',
    updated_at: new Date().toISOString(),
  };

  const DEFAULT_THEME = {
    id: 1,
    theme_name: 'Default Professional',
    primary_color: '#2563EB',
    secondary_color: '#4F46E5',
    accent_color: '#F59E0B',
    background_color: '#F8FAFC',
    surface_color: '#FFFFFF',
    text_color: '#0F172A',
    secondary_text_color: '#475569',
    border_color: '#E2E8F0',
    sidebar_color: '#FFFFFF',
    header_color: '#FFFFFF',
    button_color: '#2563EB',
    link_color: '#2563EB',
    font_family: 'Sora',
    heading_font: 'Sora',
    body_font: 'Sora',
    base_font_size: '16px',
    heading_weight: '700',
    body_weight: '400',
    border_radius: '16px',
    button_radius: '12px',
    input_radius: '12px',
    container_spacing: '24px',
    button_style: 'solid',
    shadow_intensity: 'medium',
    sidebar_width: '256px',
    color_mode: 'light',
    is_active: true,
    is_draft: false,
    updated_by: 'admin',
    updated_at: new Date().toISOString(),
  };

  if (cleanUrl === '/public/website-config') {
    return {
      branding: getStore('website_branding', DEFAULT_BRANDING),
      theme: getStore('website_theme_published', DEFAULT_THEME),
    };
  }

  if (cleanUrl === '/admin/branding') {
    const current = getStore('website_branding', DEFAULT_BRANDING);
    if (method.toLowerCase() === 'put' || method.toLowerCase() === 'post') {
      const updated = { ...current, ...parsedData, updated_at: new Date().toISOString() };
      setStore('website_branding', updated);
      const logs = getStore('activity_logs', []);
      logs.unshift({
        id: Date.now(),
        actor: 'admin',
        role: 'ADMIN',
        action: 'WEBSITE_BRANDING_UPDATED',
        entity: 'WebsiteBranding #1',
        metadata: `Updated site branding (${updated.site_name})`,
        created_at: new Date().toISOString(),
      });
      setStore('activity_logs', logs);
      return updated;
    }
    return current;
  }

  if (cleanUrl === '/admin/branding/upload' && method.toLowerCase() === 'post') {
    const current = getStore('website_branding', DEFAULT_BRANDING);
    const variant = parsedData.variant || 'primary_logo';
    const dataUrl = parsedData.data_url || parsedData.url || '/beat-logo.png';
    if (typeof dataUrl === 'string' && (dataUrl.toLowerCase().includes('<script') || dataUrl.toLowerCase().includes('javascript:'))) {
      throw { response: { status: 400, data: { error: 'SVG files containing scripts are prohibited for security reasons.' } } };
    }
    const updated = { ...current, [variant]: dataUrl, updated_at: new Date().toISOString() };
    if (parsedData.site_name) updated.site_name = parsedData.site_name;
    setStore('website_branding', updated);
    const logs = getStore('activity_logs', []);
    logs.unshift({
      id: Date.now(),
      actor: 'admin',
      role: 'ADMIN',
      action: 'WEBSITE_LOGO_UPLOADED',
      entity: `WebsiteBranding (${variant})`,
      metadata: parsedData.filename || variant,
      created_at: new Date().toISOString(),
    });
    setStore('activity_logs', logs);
    return { status: 'uploaded', variant, url: dataUrl, branding: updated };
  }

  if (cleanUrl === '/admin/branding/logo' && method.toLowerCase() === 'delete') {
    const current = getStore('website_branding', DEFAULT_BRANDING);
    const variant = parsedData.variant || 'all';
    let updated;
    if (variant === 'all') {
      updated = { ...DEFAULT_BRANDING, site_name: current.site_name, updated_at: new Date().toISOString() };
    } else {
      updated = { ...current, [variant]: '/beat-logo.png', updated_at: new Date().toISOString() };
    }
    setStore('website_branding', updated);
    return { status: 'reset', branding: updated };
  }

  if (cleanUrl === '/admin/theme') {
    const published = getStore('website_theme_published', DEFAULT_THEME);
    const draft = getStore('website_theme_draft', null);
    if (method.toLowerCase() === 'put') {
      const updated = { ...published, ...parsedData, is_active: true, is_draft: false, updated_at: new Date().toISOString() };
      setStore('website_theme_published', updated);
      return updated;
    }
    return { published, draft };
  }

  if (cleanUrl === '/admin/theme/draft' && method.toLowerCase() === 'post') {
    const published = getStore('website_theme_published', DEFAULT_THEME);
    const currentDraft = getStore('website_theme_draft', published);
    const updatedDraft = { ...currentDraft, ...parsedData, is_draft: true, is_active: false, updated_at: new Date().toISOString() };
    setStore('website_theme_draft', updatedDraft);
    const logs = getStore('activity_logs', []);
    logs.unshift({
      id: Date.now(),
      actor: 'admin',
      role: 'ADMIN',
      action: 'WEBSITE_THEME_DRAFT_SAVED',
      entity: 'WebsiteTheme (Draft)',
      metadata: updatedDraft.theme_name,
      created_at: new Date().toISOString(),
    });
    setStore('activity_logs', logs);
    return { status: 'draft_saved', draft: updatedDraft };
  }

  if (cleanUrl === '/admin/theme/publish' && method.toLowerCase() === 'post') {
    const published = getStore('website_theme_published', DEFAULT_THEME);
    const draft = getStore('website_theme_draft', null);
    const base = Object.keys(parsedData || {}).length > 0 ? { ...published, ...parsedData } : (draft || published);
    const nextPublished = { ...base, is_active: true, is_draft: false, updated_at: new Date().toISOString() };
    setStore('website_theme_published', nextPublished);
    localStorage.removeItem('beat_mock_v2_website_theme_draft');
    const logs = getStore('activity_logs', []);
    logs.unshift({
      id: Date.now(),
      actor: 'admin',
      role: 'ADMIN',
      action: 'WEBSITE_THEME_PUBLISHED',
      entity: 'WebsiteTheme (Published)',
      metadata: `${nextPublished.theme_name} (${nextPublished.primary_color})`,
      created_at: new Date().toISOString(),
    });
    setStore('activity_logs', logs);
    return { status: 'published', theme: nextPublished };
  }

  if (cleanUrl === '/admin/theme/reset' && method.toLowerCase() === 'post') {
    const resetTheme = { ...DEFAULT_THEME, updated_at: new Date().toISOString() };
    setStore('website_theme_published', resetTheme);
    localStorage.removeItem('beat_mock_v2_website_theme_draft');
    const logs = getStore('activity_logs', []);
    logs.unshift({
      id: Date.now(),
      actor: 'admin',
      role: 'ADMIN',
      action: 'WEBSITE_THEME_RESET',
      entity: 'WebsiteTheme #1',
      metadata: 'Reset to Default Professional',
      created_at: new Date().toISOString(),
    });
    setStore('activity_logs', logs);
    return { status: 'reset', theme: resetTheme };
  }

  // 22. HR Intern Departments, Programs & Bulk CSV/Excel Import & History
  const DEFAULT_DEPARTMENTS = [
    { id: 1, name: 'Data Analytics', code: 'DATA', description: 'Business Intelligence, SQL, Python, and Statistical Modeling', head_of_department: 'David Miller', is_active: true, intern_count: 2 },
    { id: 2, name: 'Software Engineering', code: 'SWE', description: 'Full-Stack Web, API Architecture, and Microservices', head_of_department: 'David Miller', is_active: true, intern_count: 1 },
    { id: 3, name: 'Artificial Intelligence & ML', code: 'AIML', description: 'Deep Learning, NLP, Predictive Modeling, and MLOps', head_of_department: 'David Miller', is_active: true, intern_count: 1 },
    { id: 4, name: 'Cloud & DevOps', code: 'CLOUD', description: 'Cloud Infrastructure, CI/CD Pipelines, and Kubernetes', head_of_department: 'Sarah Connor', is_active: true, intern_count: 0 },
    { id: 5, name: 'Product & UI/UX Design', code: 'DESIGN', description: 'User Research, Design Systems, and Interactive Prototyping', head_of_department: 'Sarah Connor', is_active: true, intern_count: 0 },
    { id: 6, name: 'Cybersecurity', code: 'SEC', description: 'Application Security, IAM Governance, and Threat Analysis', head_of_department: 'System Administrator', is_active: true, intern_count: 0 },
  ];

  const DEFAULT_PROGRAMS = [
    { id: 1, title: 'Data Analytics Internship Program', code: 'PROG-DA', department: 'Data Analytics', department_name: 'Data Analytics', duration_weeks: 12, description: 'Comprehensive data analytics and BI cohort', skills_covered: ['Python', 'SQL', 'Power BI', 'Tableau', 'Excel'], is_active: true },
    { id: 2, title: 'Full-Stack Software Engineering Cohort', code: 'PROG-SWE', department: 'Software Engineering', department_name: 'Software Engineering', duration_weeks: 12, description: 'Production web application engineering', skills_covered: ['React', 'Next.js', 'Python', 'Django', 'PostgreSQL'], is_active: true },
    { id: 3, title: 'Applied AI & Machine Learning Track', code: 'PROG-AI', department: 'Artificial Intelligence & ML', department_name: 'Artificial Intelligence & ML', duration_weeks: 16, description: 'Predictive modeling and generative AI engineering', skills_covered: ['Python', 'Scikit-Learn', 'PyTorch', 'SQL'], is_active: true },
    { id: 4, title: 'Cloud Infrastructure & DevOps Bootcamp', code: 'PROG-CLD', department: 'Cloud & DevOps', department_name: 'Cloud & DevOps', duration_weeks: 8, description: 'Containerization and cloud deployment automation', skills_covered: ['Docker', 'GitHub Actions', 'Linux', 'PostgreSQL'], is_active: true },
  ];

  const DEFAULT_IMPORT_HISTORY = [
    {
      id: 101,
      file_name: 'summer_cohort_2026_batch1.xlsx',
      file_type: 'XLSX',
      total_records: 15,
      successful_records: 14,
      failed_records: 1,
      skipped_records: 0,
      updated_records: 0,
      import_status: 'PARTIAL',
      imported_by_name: 'Sarah Connor',
      imported_at: new Date(Date.now() - 3 * 86400000).toISOString(),
      error_details: [
        {
          row_number: 9,
          full_name: 'Vikram Singh',
          email: 'vikram.invalid-email',
          phone: '+91 9822011223',
          department: 'Data Analytics',
          internship_role: 'Data Analyst Intern',
          error_reason: 'Invalid email format (vikram.invalid-email)',
        },
      ],
    },
  ];

  if (cleanUrl === '/hr/departments' || cleanUrl === '/admin/departments') {
    const depts = getStore('hr_departments', DEFAULT_DEPARTMENTS);
    const interns = getStore('interns', Object.values(INITIAL_USERS).filter(u => u.role === 'INTERN'));
    if (method.toLowerCase() === 'post') {
      const newD = {
        id: Date.now(),
        name: parsedData.name,
        code: (parsedData.code || parsedData.name.slice(0, 4)).toUpperCase(),
        description: parsedData.description || '',
        head_of_department: parsedData.head_of_department || 'David Miller',
        is_active: parsedData.is_active !== false,
        created_at: new Date().toISOString(),
      };
      depts.push(newD);
      setStore('hr_departments', depts);
      return newD;
    }
    return depts.map(d => ({
      ...d,
      intern_count: interns.filter(i => (i.department_name || i.department || '').toLowerCase() === d.name.toLowerCase()).length,
    }));
  }

  if (cleanUrl.match(/^\/(hr|admin)\/departments\/\d+$/)) {
    const dId = parseInt(cleanUrl.split('/')[3]);
    const depts = getStore('hr_departments', DEFAULT_DEPARTMENTS);
    if (method.toLowerCase() === 'patch' || method.toLowerCase() === 'put') {
      const target = depts.find(d => d.id === dId);
      if (target) {
        Object.assign(target, parsedData);
        setStore('hr_departments', depts);
      }
      return target || { status: 'updated' };
    }
    if (method.toLowerCase() === 'delete') {
      setStore('hr_departments', depts.filter(d => d.id !== dId));
      return { status: 'deleted' };
    }
  }

  const DEFAULT_SOURCES = [
    { id: 1, name: 'Direct DatGUC', code: 'DIRECT_DATGUC', description: 'Direct DatGUC university/campus placement intake', is_active: true },
    { id: 2, name: 'BEAT', code: 'BEAT', description: 'BEAT structured cohort intake (4×1-Month periods for Data Analytics)', is_active: true },
  ];

  if (cleanUrl === '/admin/sources' || cleanUrl === '/sources') {
    const sources = getStore('admin_sources', DEFAULT_SOURCES);
    if (method.toLowerCase() === 'post') {
      const newS = {
        id: Date.now(),
        name: parsedData.name,
        code: (parsedData.code || parsedData.name).toUpperCase().replace(/\s+/g, '_'),
        description: parsedData.description || '',
        is_active: parsedData.is_active !== false,
        created_at: new Date().toISOString(),
      };
      sources.push(newS);
      setStore('admin_sources', sources);
      return newS;
    }
    return sources;
  }

  if (cleanUrl.match(/^\/(admin\/)?sources\/\d+$/)) {
    const parts = cleanUrl.split('/');
    const sId = parseInt(parts[parts.length - 1]);
    const sources = getStore('admin_sources', DEFAULT_SOURCES);
    if (method.toLowerCase() === 'patch' || method.toLowerCase() === 'put') {
      const target = sources.find(s => s.id === sId);
      if (target) {
        Object.assign(target, parsedData);
        setStore('admin_sources', sources);
      }
      return target || { status: 'updated' };
    }
    if (method.toLowerCase() === 'delete') {
      setStore('admin_sources', sources.filter(s => s.id !== sId));
      return { status: 'deleted' };
    }
  }

  if (cleanUrl === '/hr/programs') {
    const progs = getStore('hr_programs', DEFAULT_PROGRAMS);
    if (method.toLowerCase() === 'post') {
      const newP = {
        id: Date.now(),
        title: parsedData.title,
        code: (parsedData.code || `PROG-${Date.now().toString().slice(-3)}`).toUpperCase(),
        department: parsedData.department || 'Data Analytics',
        department_name: parsedData.department || 'Data Analytics',
        duration_weeks: parseInt(parsedData.duration_weeks) || 12,
        description: parsedData.description || '',
        skills_covered: Array.isArray(parsedData.skills_covered)
          ? parsedData.skills_covered
          : String(parsedData.skills_covered || 'Python, SQL').split(',').map(s => s.trim()).filter(Boolean),
        is_active: parsedData.is_active !== false,
        created_at: new Date().toISOString(),
      };
      progs.push(newP);
      setStore('hr_programs', progs);
      return newP;
    }
    return progs;
  }

  if (cleanUrl.match(/^\/hr\/programs\/\d+$/)) {
    const pId = parseInt(cleanUrl.split('/')[3]);
    const progs = getStore('hr_programs', DEFAULT_PROGRAMS);
    if (method.toLowerCase() === 'patch' || method.toLowerCase() === 'put') {
      const target = progs.find(p => p.id === pId);
      if (target) {
        Object.assign(target, parsedData);
        setStore('hr_programs', progs);
      }
      return target || { status: 'updated' };
    }
    if (method.toLowerCase() === 'delete') {
      setStore('hr_programs', progs.filter(p => p.id !== pId));
      return { status: 'deleted' };
    }
  }

  if (cleanUrl === '/hr/interns/import/preview' && method.toLowerCase() === 'post') {
    const rows = parsedData.rows || [];
    const headers = parsedData.headers || (rows[0] ? Object.keys(rows[0]) : []);
    const depts = getStore('hr_departments', DEFAULT_DEPARTMENTS);
    const mentors = getStore('mentors', Object.values(INITIAL_USERS).filter(u => u.role === 'MENTOR'));
    const existingInterns = getStore('interns', Object.values(INITIAL_USERS).filter(u => u.role === 'INTERN'));
    const mapping = autoDetectColumnMapping(headers);
    const validation = validateInternRows(rows, mapping, depts, mentors, existingInterns);
    return {
      file_name: parsedData.file_name || 'interns_import.csv',
      file_type: parsedData.file_type || 'CSV',
      headers,
      system_fields: SYSTEM_FIELDS,
      column_mapping: mapping,
      total_records: rows.length,
      raw_rows: rows,
      validation,
    };
  }

  if (cleanUrl === '/hr/interns/import/validate' && method.toLowerCase() === 'post') {
    const rows = parsedData.rows || [];
    const mapping = parsedData.column_mapping || null;
    const depts = getStore('hr_departments', DEFAULT_DEPARTMENTS);
    const mentors = getStore('mentors', Object.values(INITIAL_USERS).filter(u => u.role === 'MENTOR'));
    const existingInterns = getStore('interns', Object.values(INITIAL_USERS).filter(u => u.role === 'INTERN'));
    return validateInternRows(rows, mapping, depts, mentors, existingInterns);
  }

  if (cleanUrl === '/hr/interns/import/confirm' && method.toLowerCase() === 'post') {
    const rows = parsedData.rows || [];
    const mapping = parsedData.column_mapping || null;
    const fileName = parsedData.file_name || 'interns_import.csv';
    const fileType = parsedData.file_type || 'CSV';
    const skipInvalid = parsedData.skip_invalid !== false;
    const duplicateAction = parsedData.duplicate_action || 'skip';
    const confirmUpdate = Boolean(parsedData.confirm_update_existing);

    const depts = getStore('hr_departments', DEFAULT_DEPARTMENTS);
    const mentors = getStore('mentors', Object.values(INITIAL_USERS).filter(u => u.role === 'MENTOR'));
    const existingInterns = getStore('interns', Object.values(INITIAL_USERS).filter(u => u.role === 'INTERN'));
    const validation = validateInternRows(rows, mapping, depts, mentors, existingInterns);
    const histories = getStore('hr_import_history', DEFAULT_IMPORT_HISTORY);

    if (!skipInvalid && validation.invalid_count > 0) {
      const failedReport = validation.rows
        .filter(r => !r.is_valid)
        .map(r => ({
          row_number: r.row_number,
          full_name: sanitizeSpreadsheetCell(r.full_name),
          email: sanitizeSpreadsheetCell(r.email),
          phone: sanitizeSpreadsheetCell(r.phone),
          department: sanitizeSpreadsheetCell(r.department),
          error_reason: r.error_reasons.join('; ') || 'Validation failed',
        }));
      const histEntry = {
        id: Date.now(),
        file_name: fileName,
        file_type: fileType,
        total_records: validation.total_records,
        successful_records: 0,
        failed_records: validation.invalid_count,
        skipped_records: validation.total_records - validation.invalid_count,
        updated_records: 0,
        import_status: 'FAILED',
        imported_by_name: activeUser?.full_name || 'Sarah Connor',
        imported_at: new Date().toISOString(),
        error_details: failedReport,
      };
      histories.unshift(histEntry);
      setStore('hr_import_history', histories);
      throw {
        response: {
          status: 400,
          data: {
            status: 'aborted',
            detail: 'Import aborted because skip_invalid is false and invalid records were found. No records were modified.',
            ...histEntry,
            failed_rows: failedReport,
          },
        },
      };
    }

    let successful = 0;
    let failed = 0;
    let skipped = 0;
    let updated = 0;
    const failedRows = [];

    validation.rows.forEach((r) => {
      if (!r.is_valid) {
        failed += 1;
        failedRows.push({
          row_number: r.row_number,
          full_name: sanitizeSpreadsheetCell(r.full_name),
          email: sanitizeSpreadsheetCell(r.email),
          phone: sanitizeSpreadsheetCell(r.phone),
          college: sanitizeSpreadsheetCell(r.college),
          course: sanitizeSpreadsheetCell(r.course),
          department: sanitizeSpreadsheetCell(r.department),
          internship_role: sanitizeSpreadsheetCell(r.internship_role),
          start_date: sanitizeSpreadsheetCell(r.start_date),
          end_date: sanitizeSpreadsheetCell(r.end_date),
          assigned_mentor: sanitizeSpreadsheetCell(r.assigned_mentor),
          status: sanitizeSpreadsheetCell(r.status),
          error_reason: r.error_reasons.join('; ') || 'Validation error',
        });
        return;
      }

      const emailLower = r.email.toLowerCase();
      const existing = existingInterns.find(i => (i.email || '').toLowerCase() === emailLower);
      const pts = r.full_name.trim().split(' ');

      if (existing) {
        if (duplicateAction === 'update' && confirmUpdate) {
          existing.first_name = pts[0] || existing.first_name;
          existing.last_name = pts.slice(1).join(' ') || existing.last_name;
          existing.full_name = r.full_name;
          existing.phone = r.phone || existing.phone;
          if (r.gender) existing.gender = r.gender;
          if (r.college) existing.college = r.college;
          if (r.course) {
            existing.course = r.course;
            existing.education_qualification = r.course;
          }
          if (r.department) {
            existing.department = r.department;
            existing.department_name = r.department;
          }
          if (r.internship_role) existing.internship_role = r.internship_role;
          if (r.start_date) existing.start_date = r.start_date;
          if (r.end_date) existing.end_date = r.end_date;
          existing.internship_duration = calculateDuration(existing.start_date, existing.end_date) || existing.internship_duration;
          if (r.mentor_id) {
            existing.assigned_mentor = r.mentor_id;
            existing.assigned_mentor_name = r.assigned_mentor;
          }
          if (r.status) {
            existing.status = r.status;
            existing.intern_status = r.status;
          }
          if (r.address) existing.address = r.address;
          updated += 1;
        } else {
          skipped += 1;
        }
        return;
      }

      const nextCodeNum = existingInterns.length + 1;
      const takenUsernames = existingInterns.map(i => i.username);
      const autoUsername = generateUniqueInternUsername(r.full_name, takenUsernames);
      const effCourseCode = r.course_code || 'INT01';
      const tempPassword = generateTemporaryPassword(r.full_name, effCourseCode);

      existingInterns.unshift({
        id: Date.now() + Math.floor(Math.random() * 10000),
        intern_code: `INT-2026-${String(nextCodeNum).padStart(4, '0')}`,
        username: autoUsername,
        first_name: pts[0] || 'Intern',
        last_name: pts.slice(1).join(' ') || '',
        full_name: r.full_name,
        fullName: r.full_name,
        email: r.email,
        phone: r.phone,
        gender: r.gender || '',
        college: r.college || '',
        course: r.course || '',
        course_name: r.course || '',
        courseName: r.course || '',
        course_code: effCourseCode,
        courseCode: effCourseCode,
        batch: r.batch || 'Batch 2026-A',
        education_qualification: r.course || '',
        department: r.department || 'Data Analytics',
        department_name: r.department || 'Data Analytics',
        internship_role: r.internship_role || r.course || 'Data Analytics Intern',
        start_date: r.start_date || '',
        joining_date: r.start_date || '',
        joiningDate: r.start_date || '',
        end_date: r.end_date || '',
        duration: r.duration || calculateDuration(r.start_date, r.end_date) || '12 weeks',
        internship_duration: r.duration || calculateDuration(r.start_date, r.end_date) || '12 weeks',
        assigned_mentor: r.mentor_id || null,
        assigned_mentor_name: r.mentor_id ? r.assigned_mentor : null,
        hr_contact: 2,
        hr_contact_name: activeUser?.full_name || 'Sarah Connor',
        status: r.status || 'Active',
        intern_status: r.status || 'Active',
        address: r.address || '',
        source: 'Bulk Import',
        role: 'INTERN',
        must_change_password: true,
        mustChangePassword: true,
        password_hash: hashCredentialSync(tempPassword),
        is_active_intern: !['Inactive', 'Terminated', 'Completed'].includes(r.status),
        created_at: new Date().toISOString(),
      });
      successful += 1;
    });

    setStore('interns', existingInterns);

    const importStatus =
      failed > 0 && (successful > 0 || updated > 0)
        ? 'PARTIAL'
        : failed > 0 && successful === 0 && updated === 0
        ? 'FAILED'
        : 'COMPLETED';

    const histRecord = {
      id: Date.now(),
      file_name: fileName,
      file_type: fileType,
      total_records: validation.total_records,
      successful_records: successful,
      failed_records: failed,
      skipped_records: skipped,
      updated_records: updated,
      import_status: importStatus,
      imported_by_name: activeUser?.full_name || 'Sarah Connor',
      imported_at: new Date().toISOString(),
      error_details: failedRows,
    };
    histories.unshift(histRecord);
    setStore('hr_import_history', histories);

    return {
      status: 'completed',
      history_id: histRecord.id,
      ...histRecord,
      failed_rows: failedRows,
    };
  }

  if (cleanUrl === '/hr/interns/import/history') {
    return getStore('hr_import_history', DEFAULT_IMPORT_HISTORY);
  }

  // 23. Phase 2: Staff Punch-In & Punch-Out Attendance System
  const todayIso = new Date().toISOString().split('T')[0];
  const DEFAULT_ATTENDANCE = [
    {
      id: 501,
      user: 2,
      employee_name: 'Sarah Connor',
      employee_code: 'HR-0002',
      role: 'HR',
      date: todayIso,
      punch_in_time: new Date(Date.now() - 5 * 3600000).toISOString(),
      punch_out_time: null,
      total_working_hours: 0,
      working_hours_display: 'Active Session',
      status: 'Present',
      notes: 'Morning HR onboarding shift',
    },
    {
      id: 502,
      user: 3,
      employee_name: 'David Miller',
      employee_code: 'MNT-0003',
      role: 'MENTOR',
      date: todayIso,
      punch_in_time: new Date(Date.now() - 7.5 * 3600000).toISOString(),
      punch_out_time: new Date(Date.now() - 0.5 * 3600000).toISOString(),
      total_working_hours: 7.0,
      working_hours_display: '7h 0m',
      status: 'Present',
      notes: 'Project evaluation & code review session',
    },
    {
      id: 503,
      user: 4,
      employee_name: 'Emma Watson',
      employee_code: 'INT-2026-0001',
      role: 'INTERN',
      date: new Date(Date.now() - 86400000).toISOString().split('T')[0],
      punch_in_time: new Date(Date.now() - 86400000 - 8 * 3600000).toISOString(),
      punch_out_time: new Date(Date.now() - 86400000 - 0.25 * 3600000).toISOString(),
      total_working_hours: 7.75,
      working_hours_display: '7h 45m',
      status: 'Present',
      notes: 'Sales Dashboard SQL modeling',
    },
  ];

  if (cleanUrl === '/attendance/today') {
    const records = getStore('staff_attendance', DEFAULT_ATTENDANCE);
    const uid = activeUser?.id || 2;
    const myRecords = records.filter(r => Number(r.user) === Number(uid));
    const activeSession = myRecords.find(r => !r.punch_out_time) || null;
    const todayRecord = myRecords.find(r => r.date === todayIso) || null;
    const totalHours = myRecords.reduce((s, r) => s + Number(r.total_working_hours || 0), 0);

    const todayAll = records.filter(r => r.date === todayIso);
    const punchedInIds = new Set(todayAll.map(r => Number(r.user)));
    const allInterns = getStore('interns', Object.values(INITIAL_USERS).filter(u => u.role === 'INTERN'));
    const allMentors = getStore('mentors', Object.values(INITIAL_USERS).filter(u => u.role === 'MENTOR'));
    const allStaff = [INITIAL_USERS.hr_manager, ...allMentors, ...allInterns];
    const notPunchedIn = allStaff
      .filter(u => !punchedInIds.has(Number(u.id)))
      .map(u => ({
        id: u.id,
        name: u.full_name || u.username,
        role: u.role,
        email: u.email,
      }));
    const notPunchedOut = todayAll
      .filter(r => !r.punch_out_time)
      .map(r => ({
        id: r.user,
        name: r.employee_name,
        role: r.role,
        punch_in_time: r.punch_in_time,
      }));

    return {
      today_date: todayIso,
      is_punched_in: Boolean(activeSession),
      has_completed_today: Boolean(todayRecord && todayRecord.punch_out_time),
      active_session: activeSession,
      today_record: todayRecord,
      my_total_hours: Number(totalHours.toFixed(2)),
      my_days_present: myRecords.length,
      admin_summary: {
        total_present_today: todayAll.length,
        currently_punched_in: notPunchedOut.length,
        completed_shift_today: todayAll.filter(r => Boolean(r.punch_out_time)).length,
        not_punched_in_count: notPunchedIn.length,
        not_punched_in_staff: notPunchedIn,
        not_punched_out_staff: notPunchedOut,
      },
    };
  }

  if (cleanUrl === '/attendance/punch-in' && method.toLowerCase() === 'post') {
    const records = getStore('staff_attendance', DEFAULT_ATTENDANCE);
    const uid = activeUser?.id || 2;
    const activeSession = records.find(r => Number(r.user) === Number(uid) && !r.punch_out_time);
    if (activeSession) {
      throw {
        response: {
          status: 400,
          data: { detail: 'You already have an active punch-in session. Please punch out first.' },
        },
      };
    }
    const existingToday = records.find(r => Number(r.user) === Number(uid) && r.date === todayIso);
    if (existingToday) {
      throw {
        response: {
          status: 400,
          data: { detail: 'You have already completed your attendance punch-in for today.' },
        },
      };
    }
    const role = activeUser?.role || 'HR';
    const prefix = role === 'HR' ? 'HR' : role === 'MENTOR' ? 'MNT' : role === 'ADMIN' ? 'ADM' : 'INT';
    const newRec = {
      id: Date.now(),
      user: uid,
      employee_name: activeUser?.full_name || activeUser?.username || 'Staff User',
      employee_code: activeUser?.intern_code || `${prefix}-${String(uid).padStart(4, '0')}`,
      role,
      date: todayIso,
      punch_in_time: new Date().toISOString(),
      punch_out_time: null,
      total_working_hours: 0,
      working_hours_display: 'Active Session',
      status: 'Present',
      notes: parsedData?.notes || '',
    };
    records.unshift(newRec);
    setStore('staff_attendance', records);
    return newRec;
  }

  if (cleanUrl === '/attendance/punch-out' && method.toLowerCase() === 'post') {
    const records = getStore('staff_attendance', DEFAULT_ATTENDANCE);
    const uid = activeUser?.id || 2;
    const activeSession = records.find(r => Number(r.user) === Number(uid) && !r.punch_out_time);
    if (!activeSession) {
      throw {
        response: {
          status: 400,
          data: { detail: 'Cannot punch out without an active punch-in session.' },
        },
      };
    }
    const now = new Date();
    const punchIn = new Date(activeSession.punch_in_time);
    const diffSecs = Math.max(1, Math.round((now.getTime() - punchIn.getTime()) / 1000));
    const hrsDec = Number((diffSecs / 3600).toFixed(2));
    const hrs = Math.floor(diffSecs / 3600);
    const mins = Math.floor((diffSecs % 3600) / 60);
    const secs = diffSecs % 60;
    activeSession.punch_out_time = now.toISOString();
    activeSession.total_working_hours = hrsDec;
    activeSession.working_hours_display = hrs > 0 ? `${hrs}h ${mins}m` : mins > 0 ? `${mins}m ${secs}s` : `${secs}s`;
    if (parsedData?.notes) activeSession.notes = parsedData.notes;
    setStore('staff_attendance', records);
    return activeSession;
  }

  if (cleanUrl === '/attendance') {
    const records = getStore('staff_attendance', DEFAULT_ATTENDANCE);
    const role = activeUser?.role || 'HR';
    if (role === 'ADMIN' || role === 'HR') {
      return records;
    }
    return records.filter(r => Number(r.user) === Number(activeUser?.id || 4));
  }

  // 24. Phase 4: Internship Structure Management
  const DEFAULT_STRUCTURES = [
    { id: 1, department: 'Data Analytics', source: 'BEAT', total_duration_months: 4, total_duration: '4 Months', number_of_projects: 4, description: 'Automated 4-Month BEAT Data Analytics Track (4 × 1-Month Periods)', is_active: true, active_internships_count: 1, created_at: '2026-06-01T09:00:00Z', updated_at: '2026-06-01T09:00:00Z' },
    { id: 2, department: 'Data Analytics', source: 'Direct DatGUC', total_duration_months: 2, total_duration: '2 Months', number_of_projects: 2, description: 'Direct DatGUC Data Analytics Track (2 Months / 2 Projects)', is_active: true, active_internships_count: 0, created_at: '2026-06-01T09:00:00Z', updated_at: '2026-06-01T09:00:00Z' },
    { id: 3, department: 'HR Analytics', source: 'ALL', total_duration_months: 2, total_duration: '2 Months', number_of_projects: 2, description: 'HR Analytics Standard Structure (2 Months / 2 Projects)', is_active: true, active_internships_count: 0, created_at: '2026-06-01T09:00:00Z', updated_at: '2026-06-01T09:00:00Z' },
    { id: 4, department: 'Data Science', source: 'ALL', total_duration_months: 3, total_duration: '3 Months', number_of_projects: 3, description: 'Data Science Advanced Track (3 Months / 3 Projects)', is_active: true, active_internships_count: 1, created_at: '2026-06-01T09:00:00Z', updated_at: '2026-06-01T09:00:00Z' },
    { id: 5, department: 'Financial Analytics', source: 'ALL', total_duration_months: 2, total_duration: '2 Months', number_of_projects: 2, description: 'Financial Analytics Track (2 Months / 2 Projects)', is_active: true, active_internships_count: 1, created_at: '2026-06-01T09:00:00Z', updated_at: '2026-06-01T09:00:00Z' },
    { id: 6, department: 'Healthcare Analytics', source: 'ALL', total_duration_months: 2, total_duration: '2 Months', number_of_projects: 2, description: 'Healthcare Analytics Track (2 Months / 2 Projects)', is_active: true, active_internships_count: 0, created_at: '2026-06-01T09:00:00Z', updated_at: '2026-06-01T09:00:00Z' },
    { id: 7, department: 'Other', source: 'ALL', total_duration_months: 1, total_duration: '1 Month', number_of_projects: 1, description: 'General Internship Structure (1 Month / 1 Project)', is_active: true, active_internships_count: 0, created_at: '2026-06-01T09:00:00Z', updated_at: '2026-06-01T09:00:00Z' },
  ];

  if (cleanUrl === '/internship-structures') {
    const structs = getStore('internship_structures', DEFAULT_STRUCTURES);
    if (method.toLowerCase() === 'post') {
      const dept = (parsedData.department || 'Data Analytics').trim();
      const src = (parsedData.source || 'ALL').trim();
      const months = Number(parsedData.total_duration_months || 1);
      const numProj = Number(parsedData.number_of_projects || 1);
      if (isSpecialBeatDataAnalytics(dept, src) && (months !== 4 || numProj !== 4)) {
        throw {
          response: {
            status: 400,
            data: { detail: 'For Data Analytics + BEAT, total duration must be 4 Months and number of projects must be 4.' },
          },
        };
      }
      if (structs.some(s => s.department.toLowerCase() === dept.toLowerCase() && (s.source || 'ALL').toLowerCase() === src.toLowerCase())) {
        throw {
          response: {
            status: 400,
            data: { detail: `An internship structure for department '${dept}' and source '${src}' already exists.` },
          },
        };
      }
      const newS = {
        id: Date.now(),
        department: dept,
        source: src,
        total_duration_months: months,
        total_duration: `${months} ${months === 1 ? 'Month' : 'Months'}`,
        number_of_projects: numProj,
        description: parsedData.description || '',
        is_active: parsedData.is_active !== false,
        active_internships_count: 0,
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
      };
      structs.push(newS);
      setStore('internship_structures', structs);
      return newS;
    }
    return structs;
  }

  if (cleanUrl.match(/^\/internship-structures\/\d+$/)) {
    const sId = parseInt(cleanUrl.split('/')[2]);
    const structs = getStore('internship_structures', DEFAULT_STRUCTURES);
    if (method.toLowerCase() === 'patch' || method.toLowerCase() === 'put') {
      const target = structs.find(s => s.id === sId);
      if (target) {
        const months = Number(parsedData.total_duration_months ?? target.total_duration_months);
        const numProj = Number(parsedData.number_of_projects ?? target.number_of_projects);
        const dept = parsedData.department || target.department;
        const src = parsedData.source || target.source || 'ALL';
        if (isSpecialBeatDataAnalytics(dept, src) && (months !== 4 || numProj !== 4)) {
          throw {
            response: {
              status: 400,
              data: { detail: 'For Data Analytics + BEAT, total duration must be 4 Months and number of projects must be 4.' },
            },
          };
        }
        Object.assign(target, parsedData, {
          total_duration_months: months,
          total_duration: `${months} ${months === 1 ? 'Month' : 'Months'}`,
          number_of_projects: numProj,
          updated_at: new Date().toISOString(),
        });
        setStore('internship_structures', structs);
      }
      return target || { status: 'updated' };
    }
    if (method.toLowerCase() === 'delete') {
      const target = structs.find(s => s.id === sId);
      if (target && target.active_internships_count > 0) {
        throw {
          response: {
            status: 400,
            data: { detail: 'Cannot delete this structure while it is referenced by active internships.' },
          },
        };
      }
      setStore('internship_structures', structs.filter(s => s.id !== sId));
      return { status: 'deleted' };
    }
  }

  // 25. Phase 7: Automated Internship Period Allocation & Management
  const ensureMockPeriodsAllocated = () => {
    const allInterns = getStore('interns', Object.values(INITIAL_USERS).filter(u => u.role === 'INTERN'));
    const allProjects = getStore('projects', INITIAL_PROJECTS);
    const structs = getStore('internship_structures', DEFAULT_STRUCTURES);
    let periods = getStore('internship_periods', []);

    let modified = false;
    allInterns.forEach((intern) => {
      const existingForIntern = periods.filter(p => Number(p.intern) === Number(intern.id));
      const dept = intern.department || 'Data Analytics';
      const src = intern.source || 'Direct DatGUC';
      const isBeatDA = isSpecialBeatDataAnalytics(dept, src);
      const matchedStruct =
        structs.find(s => s.department.toLowerCase() === dept.toLowerCase() && s.source.toLowerCase() === src.toLowerCase()) ||
        structs.find(s => s.department.toLowerCase() === dept.toLowerCase() && s.source === 'ALL');
      const numPeriods = isBeatDA ? 4 : (matchedStruct?.number_of_projects || 1);

      if (existingForIntern.length === 0) {
        const boundaries = calculateCalendarMonthPeriods(intern.start_date || intern.joining_date || '2026-06-01', numPeriods);
        boundaries.forEach((b, idx) => {
          const proj = allProjects[idx] || allProjects[0] || null;
          periods.push({
            id: Number(`${intern.id}0${b.period_number}`),
            intern: intern.id,
            intern_name: intern.full_name || intern.username,
            intern_code: intern.intern_code || `INT-2026-${String(intern.id).padStart(4, '0')}`,
            intern_email: intern.email,
            department: dept,
            source: src,
            period_number: b.period_number,
            period_title: b.period_title,
            start_date: b.start_date,
            end_date: b.end_date,
            duration: '1 Month',
            assigned_project: proj ? proj.id : null,
            assigned_project_title: proj ? proj.title : null,
            assigned_project_duration: proj ? (proj.project_duration || '1 Month') : '1 Month',
            assigned_mentor: intern.assigned_mentor || 3,
            assigned_mentor_name: intern.assigned_mentor_name || 'David Miller',
            status: idx === 0 && intern.id === 4 ? 'Completed' : (idx === 1 && intern.id === 4 ? 'Ongoing' : 'Not Started'),
            completion_date: idx === 0 && intern.id === 4 ? b.end_date : null,
            progress_percentage: idx === 0 && intern.id === 4 ? 100 : (idx === 1 && intern.id === 4 ? 50 : 0),
            evaluation_score: idx === 0 && intern.id === 4 ? 94.5 : null,
            evaluation_feedback: idx === 0 && intern.id === 4 ? 'Excellent execution of Period 1 Sales Dashboard deliverables.' : '',
            override_by: null,
            override_by_name: null,
            override_reason: '',
          });
        });
        modified = true;
      }
    });

    if (modified) {
      setStore('internship_periods', periods);
    }
    return periods;
  };

  if (cleanUrl === '/internship-periods/allocate' && method.toLowerCase() === 'post') {
    const internId = Number(parsedData.intern_id || parsedData.intern);
    const allInterns = getStore('interns', Object.values(INITIAL_USERS).filter(u => u.role === 'INTERN'));
    const allProjects = getStore('projects', INITIAL_PROJECTS);
    const structs = getStore('internship_structures', DEFAULT_STRUCTURES);
    const targetIntern = allInterns.find(i => Number(i.id) === internId);
    if (!targetIntern) {
      throw { response: { status: 404, data: { detail: 'Intern not found.' } } };
    }
    if (parsedData.department) {
      targetIntern.department = parsedData.department;
      targetIntern.department_name = parsedData.department;
    }
    if (parsedData.source) targetIntern.source = parsedData.source;
    if (parsedData.start_date) {
      targetIntern.start_date = parsedData.start_date;
      targetIntern.joining_date = parsedData.start_date;
    }

    const dept = targetIntern.department || 'Data Analytics';
    const src = targetIntern.source || 'Direct DatGUC';
    const isBeatDA = isSpecialBeatDataAnalytics(dept, src);
    const matchedStruct =
      structs.find(s => s.department.toLowerCase() === dept.toLowerCase() && s.source.toLowerCase() === src.toLowerCase()) ||
      structs.find(s => s.department.toLowerCase() === dept.toLowerCase() && s.source === 'ALL');
    const numPeriods = isBeatDA ? 4 : (matchedStruct?.number_of_projects || 1);
    const boundaries = calculateCalendarMonthPeriods(targetIntern.start_date || '2026-06-01', numPeriods);

    targetIntern.duration = isBeatDA ? '4 Months' : (matchedStruct?.total_duration || `${numPeriods} Months`);
    targetIntern.internship_duration = targetIntern.duration;
    targetIntern.end_date = boundaries[boundaries.length - 1].end_date;
    setStore('interns', allInterns);

    let periods = getStore('internship_periods', []).filter(p => Number(p.intern) !== internId);
    const createdPeriods = boundaries.map((b, idx) => {
      const proj = allProjects[idx] || allProjects[0] || null;
      return {
        id: Date.now() + idx,
        intern: targetIntern.id,
        intern_name: targetIntern.full_name || targetIntern.username,
        intern_code: targetIntern.intern_code || `INT-2026-${String(targetIntern.id).padStart(4, '0')}`,
        intern_email: targetIntern.email,
        department: dept,
        source: src,
        period_number: b.period_number,
        period_title: b.period_title,
        start_date: b.start_date,
        end_date: b.end_date,
        duration: '1 Month',
        assigned_project: proj ? proj.id : null,
        assigned_project_title: proj ? proj.title : null,
        assigned_project_duration: proj ? (proj.project_duration || '1 Month') : '1 Month',
        assigned_mentor: targetIntern.assigned_mentor || 3,
        assigned_mentor_name: targetIntern.assigned_mentor_name || 'David Miller',
        status: 'Not Started',
        completion_date: null,
        progress_percentage: 0,
        evaluation_score: null,
        evaluation_feedback: '',
        override_by: null,
        override_by_name: null,
        override_reason: '',
      };
    });
    periods = [...periods, ...createdPeriods];
    setStore('internship_periods', periods);

    return {
      intern_id: targetIntern.id,
      intern_name: targetIntern.full_name || targetIntern.username,
      department: dept,
      source: src,
      total_duration: targetIntern.duration,
      periods_count: createdPeriods.length,
      periods: createdPeriods,
    };
  }

  if (cleanUrl === '/internship-periods') {
    const periods = ensureMockPeriodsAllocated();
    const role = activeUser?.role || 'HR';
    if (role === 'INTERN') {
      return periods.filter(p => Number(p.intern) === Number(activeUser?.id || 4));
    }
    return periods;
  }

  if (cleanUrl.match(/^\/internship-periods\/\d+$/)) {
    const pId = parseInt(cleanUrl.split('/')[2]);
    const periods = ensureMockPeriodsAllocated();
    const allProjects = getStore('projects', INITIAL_PROJECTS);
    const allMentors = getStore('mentors', Object.values(INITIAL_USERS).filter(u => u.role === 'MENTOR'));
    if (method.toLowerCase() === 'patch' || method.toLowerCase() === 'put') {
      const target = periods.find(p => p.id === pId);
      if (target) {
        const nextStatus = parsedData.status || target.status;
        const adminOverride = Boolean(parsedData.admin_override);
        if (target.period_number > 1 && ['Ongoing', 'Under Review', 'Completed'].includes(nextStatus) && nextStatus !== target.status) {
          const prev = periods.find(
            p => Number(p.intern) === Number(target.intern) && Number(p.period_number) === Number(target.period_number) - 1
          );
          if (prev && prev.status !== 'Completed' && !adminOverride) {
            throw {
              response: {
                status: 400,
                data: {
                  detail: `Sequential Period Guard: ${prev.period_title} must be Completed before advancing ${target.period_title} to '${nextStatus}'. HR/Admin may authorize an override with a reason.`,
                },
              },
            };
          }
          if (prev && prev.status !== 'Completed' && adminOverride) {
            target.override_by_name = activeUser?.full_name || 'HR Manager';
            target.override_reason = parsedData.override_reason || 'Authorized HR/Admin sequential override';
          }
        }
        Object.assign(target, parsedData);
        if ('assigned_project' in parsedData) {
          const projObj = allProjects.find(pr => Number(pr.id) === Number(parsedData.assigned_project));
          target.assigned_project = projObj ? projObj.id : null;
          target.assigned_project_title = projObj ? proj.title : null;
          target.assigned_project_duration = projObj ? (projObj.project_duration || '1 Month') : '1 Month';
        }
        if ('assigned_mentor' in parsedData) {
          const mObj = allMentors.find(m => Number(m.id) === Number(parsedData.assigned_mentor));
          target.assigned_mentor = mObj ? mObj.id : null;
          target.assigned_mentor_name = mObj ? (mObj.full_name || mObj.username) : null;
        }
        if (target.status === 'Completed') {
          target.progress_percentage = 100;
          if (!target.completion_date) target.completion_date = new Date().toISOString().split('T')[0];
        }
        setStore('internship_periods', periods);
      }
      return target || { status: 'updated' };
    }
  }

  return { status: 'ok' };
};
