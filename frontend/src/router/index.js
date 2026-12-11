import { createRouter, createWebHistory } from 'vue-router'

const Login = () => import('../views/Login.vue')
const Register = () => import('../views/Register.vue')
const PasswordReset = () => import('../views/PasswordReset.vue')
const Dashboard = () => import('../views/Dashboard.vue')
const DashboardHome = () => import('../views/DashboardHome.vue')
const Products = () => import('../views/Products.vue')
const Alerts = () => import('../views/Alerts.vue')
const Stores = () => import('../views/Stores.vue')
const PriceHistory = () => import('../views/PriceHistory.vue')
const Settings = () => import('../views/Settings.vue')
const Users = () => import('../views/Users.vue')
const routes = [
  {
    path: '/',
    redirect: '/login'
  },

  // Login
  {
    path: '/login',
    name: 'Login',
    component: Login
  },
  {
    path: '/register',
    name: 'Register',
    component: Register
  },
  {
    path: '/reset-password',
    name: 'PasswordReset',
    component: PasswordReset
  },

  // Dashboard Layout
  {
    path: '/dashboard',
    component: Dashboard,
    meta: { requiresAuth: true },

    children: [
      // Dashboard Home
      {
        path: '',
        name: 'DashboardHome',
        component: DashboardHome
      },
      {
        path: '/dashboard/settings',
        component: Settings
      },
      // Products
      {
        path: 'products',
        name: 'Products',
        component: Products
      },

      // Stores
      {
        path: 'stores',
        name: 'Stores',
        component: Stores
      },
      {
        path: 'users',
        name: 'Users',
        component: Users
      },
      {
        path: '/price-history',
        name: 'PriceHistory',
        component: PriceHistory
      },

      // Alerts
      {
        path: 'alerts',
        name: 'Alerts',
        component: Alerts
      }
    ]
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

router.beforeEach((to) => {
  if (to.matched.some((record) => record.meta.requiresAuth)
    && !window.localStorage.getItem('access_token')) {
    return { name: 'Login' }
  }
})

export default router